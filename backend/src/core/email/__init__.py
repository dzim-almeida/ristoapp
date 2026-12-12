"""E-mail sending for every module (CORE-03). Import from here, never from the backends."""

from src.core.email.message import EmailMessage, EmailSender, EmailSendError
from src.core.email.sender import get_email_sender

__all__ = ["EmailMessage", "EmailSender", "EmailSendError", "get_email_sender"]
