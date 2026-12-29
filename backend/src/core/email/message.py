"""E-mail message, sender interface and error (CORE-03). No module knows the provider."""

from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True, slots=True)
class EmailMessage:
    to: str
    subject: str
    text: str
    html: str | None = None
    # Where replies go (the support mailbox). None: replies go to EMAIL_FROM (CORE-04)
    reply_to: str | None = None


class EmailSender(Protocol):
    async def send(self, message: EmailMessage) -> None:
        """Deliver the message or raise EmailSendError. Never logs the body."""
        ...


class EmailSendError(Exception):
    """Delivery failed. The text names the failure only, never the recipient or the content."""
