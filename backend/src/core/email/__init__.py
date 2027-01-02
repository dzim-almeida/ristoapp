"""E-mail sending for every module (CORE-03) and the shared layout (CORE-04).
Import from here, never from the backends."""

from src.core.email.layout import (
    Button,
    EmailBrand,
    Highlight,
    Paragraph,
    app_url,
    compose_email,
)
from src.core.email.message import EmailMessage, EmailSender, EmailSendError
from src.core.email.sender import get_email_sender

__all__ = [
    "Button",
    "EmailBrand",
    "EmailMessage",
    "EmailSendError",
    "EmailSender",
    "Highlight",
    "Paragraph",
    "app_url",
    "compose_email",
    "get_email_sender",
]
