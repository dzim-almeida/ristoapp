"""Picks the sender from the settings (CORE-03)."""

from functools import lru_cache

from src.core.config import get_settings
from src.core.email.backends import ConsoleEmailSender, MemoryEmailSender, ResendEmailSender
from src.core.email.message import EmailSender


@lru_cache
def get_email_sender() -> EmailSender:
    """One sender per process. Cached so the memory outbox is the same across a test."""
    settings = get_settings()
    match settings.EMAIL_BACKEND:
        case "resend":
            assert settings.RESEND_API_KEY is not None  # guaranteed by Settings
            return ResendEmailSender(settings.EMAIL_FROM, settings.RESEND_API_KEY.get_secret_value())
        case "memory":
            return MemoryEmailSender()
        case _:
            return ConsoleEmailSender(settings.EMAIL_FROM)
