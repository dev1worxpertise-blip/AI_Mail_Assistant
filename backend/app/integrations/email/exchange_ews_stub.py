"""Modular adapter stub for Exchange Server / Hybrid EWS evaluation (separate from Exchange Online)."""
from typing import Optional

from app.integrations.email.base import MailboxProvider, ProviderEmailMessage


class ExchangeEwsAdapterStub(MailboxProvider):
    """
    Placeholder adapter for organizations evaluating Exchange Server (On-Prem / Hybrid) via EWS/REST.
    Microsoft Graph API remains the recommended path for Exchange Online (Microsoft 365).
    Outlook 2016 desktop is intentionally NOT used as a backend integration layer.
    """

    provider_name = "exchange_ews"

    async def list_messages(
        self,
        mailbox_address: str,
        folder: str = "inbox",
        limit: int = 50,
        access_token: Optional[str] = None,
    ) -> list[ProviderEmailMessage]:
        raise NotImplementedError(
            "Exchange EWS adapter is registered as an evaluation stub. "
            "Configure EMAIL_PROVIDER=graph for Exchange Online or EMAIL_PROVIDER=mock for local development."
        )

    async def create_draft(
        self,
        mailbox_address: str,
        to_email: str,
        subject: str,
        body_text: str,
        reply_to_external_id: Optional[str] = None,
        access_token: Optional[str] = None,
    ) -> dict:
        raise NotImplementedError("Exchange EWS adapter is not yet activated.")

    async def send_approved_message(
        self,
        mailbox_address: str,
        to_email: str,
        subject: str,
        body_text: str,
        reply_to_external_id: Optional[str] = None,
        access_token: Optional[str] = None,
    ) -> dict:
        raise NotImplementedError("Exchange EWS adapter is not yet activated.")

    async def health_check(self) -> dict:
        return {
            "provider": "exchange_ews",
            "configured": False,
            "status": "evaluation_stub",
            "note": "Reserved for on-prem/hybrid Exchange evaluation. Graph API is recommended for Microsoft 365.",
        }
