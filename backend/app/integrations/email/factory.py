"""Factory for selecting the configured MailboxProvider."""
from app.core.config import get_settings
from app.integrations.email.base import MailboxProvider
from app.integrations.email.exchange_ews_stub import ExchangeEwsAdapterStub
from app.integrations.email.graph_provider import MicrosoftGraphProvider
from app.integrations.email.mock_provider import MockMailboxProvider


def get_mailbox_provider(override: str | None = None) -> MailboxProvider:
    name = (override or get_settings().email_provider).lower().strip()
    if name == "graph":
        return MicrosoftGraphProvider()
    if name == "exchange_ews":
        return ExchangeEwsAdapterStub()
    return MockMailboxProvider()
