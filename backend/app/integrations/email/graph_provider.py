"""Microsoft Graph API (Exchange Online) mailbox provider."""
from datetime import datetime, timezone
from typing import Optional

import httpx

from app.core.config import get_settings
from app.integrations.email.base import MailboxProvider, ProviderEmailMessage


class MicrosoftGraphProvider(MailboxProvider):
    """
    Integrates with Exchange Online / Microsoft 365 using delegated OAuth 2.0 tokens.
    Requires least-privilege scopes: User.Read, Mail.Read, Mail.ReadWrite, Mail.Send, offline_access.
    Note: Outlook 2016 desktop is NOT used as a backend API.
    """

    provider_name = "graph"

    def __init__(self) -> None:
        self.base_url = get_settings().graph_base_url.rstrip("/")

    def _headers(self, access_token: Optional[str]) -> dict[str, str]:
        if not access_token:
            raise ValueError("Microsoft Graph delegated access token is required.")
        return {
            "Authorization": f"Bearer {access_token}",
            "Content-Type": "application/json",
            "Prefer": 'outlook.body-content-type="text"',
        }

    async def list_messages(
        self,
        mailbox_address: str,
        folder: str = "inbox",
        limit: int = 50,
        access_token: Optional[str] = None,
    ) -> list[ProviderEmailMessage]:
        graph_folder = "SentItems" if folder == "sent" else "Inbox"
        url = (
            f"{self.base_url}/me/mailFolders/{graph_folder}/messages"
            f"?$top={min(limit, 100)}"
            "&$select=id,conversationId,subject,from,toRecipients,ccRecipients,body,receivedDateTime,sentDateTime,isRead"
            "&$orderby=receivedDateTime desc"
        )
        async with httpx.AsyncClient(timeout=20.0) as client:
            resp = await client.get(url, headers=self._headers(access_token))
            resp.raise_for_status()
            items = resp.json().get("value", [])

        messages: list[ProviderEmailMessage] = []
        for item in items:
            sender = (item.get("from") or {}).get("emailAddress") or {}
            raw_dt = item.get("receivedDateTime") or item.get("sentDateTime")
            dt = datetime.fromisoformat(raw_dt.replace("Z", "+00:00")) if raw_dt else datetime.now(timezone.utc)
            to_list = [
                {"name": r["emailAddress"].get("name", ""), "email": r["emailAddress"].get("address", "")}
                for r in item.get("toRecipients", [])
                if r.get("emailAddress")
            ]
            cc_list = [
                {"name": r["emailAddress"].get("name", ""), "email": r["emailAddress"].get("address", "")}
                for r in item.get("ccRecipients", [])
                if r.get("emailAddress")
            ]
            messages.append(
                ProviderEmailMessage(
                    external_id=item["id"],
                    conversation_id=item.get("conversationId", item["id"]),
                    folder=folder,
                    subject=item.get("subject") or "(No Subject)",
                    sender_name=sender.get("name", ""),
                    sender_email=sender.get("address", ""),
                    recipients=to_list,
                    cc=cc_list,
                    body_raw=(item.get("body") or {}).get("content", ""),
                    received_at=dt,
                    is_read=bool(item.get("isRead", False)),
                )
            )
        return messages

    async def create_draft(
        self,
        mailbox_address: str,
        to_email: str,
        subject: str,
        body_text: str,
        reply_to_external_id: Optional[str] = None,
        cc_emails: Optional[list[str]] = None,
        reply_all: bool = False,
        access_token: Optional[str] = None,
    ) -> dict:
        headers = self._headers(access_token)
        clean_cc = [c.strip() for c in (cc_emails or []) if c.strip()]
        async with httpx.AsyncClient(timeout=20.0) as client:
            if reply_to_external_id:
                action = "createReplyAll" if reply_all else "createReply"
                create_resp = await client.post(
                    f"{self.base_url}/me/messages/{reply_to_external_id}/{action}",
                    headers=headers,
                    json={},
                )
                create_resp.raise_for_status()
                draft_obj = create_resp.json()
                draft_id = draft_obj["id"]

                patch_body: dict = {
                    "body": {"contentType": "Text", "content": body_text},
                }
                if clean_cc:
                    existing_cc = [
                        r["emailAddress"]["address"]
                        for r in draft_obj.get("ccRecipients", [])
                        if r.get("emailAddress", {}).get("address")
                    ]
                    merged_cc = list(dict.fromkeys(existing_cc + clean_cc))
                    patch_body["ccRecipients"] = [{"emailAddress": {"address": addr}} for addr in merged_cc]

                patch_resp = await client.patch(
                    f"{self.base_url}/me/messages/{draft_id}",
                    headers=headers,
                    json=patch_body,
                )
                patch_resp.raise_for_status()
                patched = patch_resp.json()
                return {
                    "status": "saved_to_outlook_drafts",
                    "provider": "graph",
                    "draft_id": draft_id,
                    "web_link": patched.get("webLink") or draft_obj.get("webLink", ""),
                    "reply_all": reply_all,
                }

            payload: dict = {
                "subject": subject,
                "body": {"contentType": "Text", "content": body_text},
                "toRecipients": [{"emailAddress": {"address": to_email}}],
            }
            if clean_cc:
                payload["ccRecipients"] = [{"emailAddress": {"address": addr}} for addr in clean_cc]
            resp = await client.post(f"{self.base_url}/me/messages", headers=headers, json=payload)
            resp.raise_for_status()
            created = resp.json()
            return {
                "status": "saved_to_outlook_drafts",
                "provider": "graph",
                "draft_id": created.get("id"),
                "web_link": created.get("webLink", ""),
                "reply_all": False,
            }

    async def send_approved_message(
        self,
        mailbox_address: str,
        to_email: str,
        subject: str,
        body_text: str,
        reply_to_external_id: Optional[str] = None,
        cc_emails: Optional[list[str]] = None,
        reply_all: bool = False,
        access_token: Optional[str] = None,
    ) -> dict:
        clean_cc = [c.strip() for c in (cc_emails or []) if c.strip()]
        msg: dict = {
            "subject": subject,
            "body": {"contentType": "Text", "content": body_text},
            "toRecipients": [{"emailAddress": {"address": to_email}}],
        }
        if clean_cc:
            msg["ccRecipients"] = [{"emailAddress": {"address": addr}} for addr in clean_cc]
        payload = {"message": msg, "saveToSentItems": True}
        url = f"{self.base_url}/me/sendMail"
        async with httpx.AsyncClient(timeout=20.0) as client:
            resp = await client.post(url, headers=self._headers(access_token), json=payload)
            resp.raise_for_status()
        return {
            "status": "sent",
            "provider": "graph",
            "mailbox": mailbox_address,
            "to": to_email,
            "cc": clean_cc,
            "reply_all": reply_all,
        }

    async def set_read_status(
        self,
        external_id: str,
        is_read: bool,
        access_token: Optional[str] = None,
    ) -> dict:
        url = f"{self.base_url}/me/messages/{external_id}"
        async with httpx.AsyncClient(timeout=15.0) as client:
            resp = await client.patch(url, headers=self._headers(access_token), json={"isRead": bool(is_read)})
            resp.raise_for_status()
        return {"status": "synced", "provider": "graph", "is_read": bool(is_read)}

    async def list_attachments(
        self,
        external_id: str,
        access_token: Optional[str] = None,
    ) -> list[dict]:
        url = f"{self.base_url}/me/messages/{external_id}/attachments?$select=id,name,contentType,size,isInline"
        async with httpx.AsyncClient(timeout=15.0) as client:
            resp = await client.get(url, headers=self._headers(access_token))
            resp.raise_for_status()
            items = resp.json().get("value", [])
        return [
            {
                "id": a["id"],
                "name": a.get("name") or "attachment",
                "content_type": a.get("contentType") or "application/octet-stream",
                "size": int(a.get("size") or 0),
                "is_inline": bool(a.get("isInline", False)),
            }
            for a in items
            if not a.get("isInline", False)
        ]

    async def download_attachment(
        self,
        external_id: str,
        attachment_id: str,
        access_token: Optional[str] = None,
    ) -> tuple[bytes, str, str]:
        headers = self._headers(access_token)
        meta_url = f"{self.base_url}/me/messages/{external_id}/attachments/{attachment_id}?$select=name,contentType"
        val_url = f"{self.base_url}/me/messages/{external_id}/attachments/{attachment_id}/$value"
        async with httpx.AsyncClient(timeout=30.0) as client:
            meta_resp = await client.get(meta_url, headers=headers)
            meta_resp.raise_for_status()
            meta = meta_resp.json()
            data_resp = await client.get(val_url, headers={"Authorization": headers["Authorization"]})
            data_resp.raise_for_status()
        return (
            data_resp.content,
            meta.get("name") or "attachment",
            meta.get("contentType") or "application/octet-stream",
        )

    async def health_check(self) -> dict:
        settings = get_settings()
        return {
            "provider": "graph",
            "configured": settings.is_entra_configured,
            "base_url": self.base_url,
            "required_scopes": settings.least_privilege_scopes,
        }
