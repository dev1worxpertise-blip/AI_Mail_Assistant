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
        access_token: Optional[str] = None,
    ) -> dict:
        payload = {
            "subject": subject,
            "body": {"contentType": "Text", "content": body_text},
            "toRecipients": [{"emailAddress": {"address": to_email}}],
        }
        url = (
            f"{self.base_url}/me/messages/{reply_to_external_id}/createReply"
            if reply_to_external_id
            else f"{self.base_url}/me/messages"
        )
        async with httpx.AsyncClient(timeout=20.0) as client:
            resp = await client.post(url, headers=self._headers(access_token), json=payload)
            resp.raise_for_status()
            return {"status": "created", "provider": "graph", "draft_id": resp.json().get("id")}

    async def send_approved_message(
        self,
        mailbox_address: str,
        to_email: str,
        subject: str,
        body_text: str,
        reply_to_external_id: Optional[str] = None,
        access_token: Optional[str] = None,
    ) -> dict:
        payload = {
            "message": {
                "subject": subject,
                "body": {"contentType": "Text", "content": body_text},
                "toRecipients": [{"emailAddress": {"address": to_email}}],
            },
            "saveToSentItems": True,
        }
        url = f"{self.base_url}/me/sendMail"
        async with httpx.AsyncClient(timeout=20.0) as client:
            resp = await client.post(url, headers=self._headers(access_token), json=payload)
            resp.raise_for_status()
        return {"status": "sent", "provider": "graph", "mailbox": mailbox_address, "to": to_email}

    async def health_check(self) -> dict:
        settings = get_settings()
        return {
            "provider": "graph",
            "configured": settings.is_entra_configured,
            "base_url": self.base_url,
            "required_scopes": settings.least_privilege_scopes,
        }
