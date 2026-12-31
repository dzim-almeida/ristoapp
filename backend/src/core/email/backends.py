"""The three senders: console (development), memory (tests) and Resend (production)."""

import logging

import httpx

from src.core.email.message import EmailMessage, EmailSendError

logger = logging.getLogger(__name__)

RESEND_API_URL = "https://api.resend.com/emails"
RESEND_TIMEOUT_SECONDS = 10.0


class ConsoleEmailSender:
    """Development only (production refuses it): the whole message goes to the console,
    so a developer can read a reset code. The console handler of `src.core` is INFO; main.log
    only keeps warnings, so the body never reaches a file."""

    def __init__(self, sender: str) -> None:
        self._sender = sender

    async def send(self, message: EmailMessage) -> None:
        logger.info(
            "email_console from=%s to=%s subject=%s reply_to=%s\n%s",
            self._sender, message.to, message.subject, message.reply_to, message.text,
        )


class MemoryEmailSender:
    """Tests only: keeps every message in `outbox`."""

    def __init__(self) -> None:
        self.outbox: list[EmailMessage] = []

    async def send(self, message: EmailMessage) -> None:
        self.outbox.append(message)


class ResendEmailSender:
    """Resend HTTP API (port 443: Render's free plan blocks SMTP)."""

    def __init__(self, sender: str, api_key: str, transport: httpx.AsyncBaseTransport | None = None) -> None:
        self._sender = sender
        self._api_key = api_key
        self._transport = transport  # tests inject an httpx.MockTransport

    async def send(self, message: EmailMessage) -> None:
        payload: dict[str, object] = {
            "from": self._sender,
            "to": [message.to],
            "subject": message.subject,
            "text": message.text,
        }
        if message.html is not None:
            payload["html"] = message.html
        if message.reply_to is not None:
            payload["reply_to"] = [message.reply_to]  # the API takes a list
        try:
            async with httpx.AsyncClient(timeout=RESEND_TIMEOUT_SECONDS, transport=self._transport) as client:
                response = await client.post(
                    RESEND_API_URL,
                    json=payload,
                    headers={"Authorization": f"Bearer {self._api_key}"},
                )
        except httpx.HTTPError as exc:
            # The exception text may carry the URL or the request: keep only its type
            raise EmailSendError(f"Email provider unreachable: {type(exc).__name__}") from None
        if not response.is_success:
            # The provider's error body may repeat the recipient: it stays out of the exception
            raise EmailSendError(f"Email provider answered {response.status_code}")
