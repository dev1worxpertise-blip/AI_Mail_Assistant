"""Abstract MailboxProvider interface — keeps Exchange Online / Graph / EWS / Mock decoupled."""
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional


@dataclass
class ProviderEmailMessage:
    external_id: str
    conversation_id: str
    folder: str  # "inbox" | "sent"
    subject: str
    sender_name: str
    sender_email: str
    recipients: list[dict[str, str]]
    body_raw: str
    received_at: datetime
    is_read: bool = False
    cc: list[dict[str, str]] = field(default_factory=list)


class MailboxProvider(ABC):
    """
    Least-privilege, human-in-the-loop mailbox integration contract.
    Intentionally excludes auto-delete and auto-forward methods.
    """

    provider_name: str = "abstract"

    @abstractmethod
    async def list_messages(
        self,
        mailbox_address: str,
        folder: str = "inbox",
        limit: int = 50,
        access_token: Optional[str] = None,
    ) -> list[ProviderEmailMessage]:
        raise NotImplementedError

    @abstractmethod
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
        raise NotImplementedError

    @abstractmethod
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
        """Called ONLY after explicit user approval."""
        raise NotImplementedError

    async def set_read_status(
        self,
        external_id: str,
        is_read: bool,
        access_token: Optional[str] = None,
    ) -> dict:
        return {"status": "skipped", "provider": self.provider_name, "is_read": is_read}

    async def list_attachments(
        self,
        external_id: str,
        access_token: Optional[str] = None,
    ) -> list[dict]:
        return []

    async def download_attachment(
        self,
        external_id: str,
        attachment_id: str,
        access_token: Optional[str] = None,
    ) -> tuple[bytes, str, str]:
        raise NotImplementedError("Attachment download is not supported by this provider.")

    @abstractmethod
    async def health_check(self) -> dict:
        raise NotImplementedError
