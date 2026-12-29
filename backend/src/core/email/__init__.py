"""E-mail sending for every module (CORE-03) and the shared layout (CORE-04).
Import from here, never from the backends."""

from src.core.email.layout import EmailBrand, Highlight, Paragraph, compose_email
from src.core.email.message import EmailMessage, EmailSender, EmailSendError
from src.core.email.sender import get_email_sender

__all__ = [
    "EmailBrand",
    "EmailMessage",
    "EmailSendError",
    "EmailSender",
    "Highlight",
    "Paragraph",
    "compose_email",
    "get_email_sender",
]
