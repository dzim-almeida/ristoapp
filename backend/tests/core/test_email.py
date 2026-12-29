"""CORE-03: e-mail senders (console, memory, Resend) and the sender factory."""

import json
import logging

import httpx
import pytest
from pydantic import SecretStr

from src.core.config import get_settings
from src.core.email import EmailMessage, EmailSendError, get_email_sender
from src.core.email.backends import (
    RESEND_API_URL,
    ConsoleEmailSender,
    MemoryEmailSender,
    ResendEmailSender,
)

RECIPIENT = "admin@restaurante-exemplo.com"
SUBJECT = "Seu código de verificação"
API_KEY = "re_test_key_not_real"


def _message(html: str | None = "<p>Código 123456</p>", reply_to: str | None = None) -> EmailMessage:
    return EmailMessage(to=RECIPIENT, subject=SUBJECT, text="Código 123456", html=html, reply_to=reply_to)


@pytest.fixture
def factory_env(monkeypatch):
    """Lets a test pick the backend through the environment and resets both caches."""

    def apply(backend: str, api_key: str | None = None) -> None:
        monkeypatch.setenv("EMAIL_BACKEND", backend)
        if api_key is None:
            monkeypatch.delenv("RESEND_API_KEY", raising=False)
        else:
            monkeypatch.setenv("RESEND_API_KEY", api_key)
        get_settings.cache_clear()
        get_email_sender.cache_clear()

    yield apply
    get_settings.cache_clear()
    get_email_sender.cache_clear()


@pytest.mark.anyio
async def test_memory_sender_keeps_the_message_in_the_outbox():
    """CORE-03 · case 01."""
    sender = MemoryEmailSender()
    message = _message()

    await sender.send(message)

    assert sender.outbox == [message]


@pytest.mark.anyio
async def test_console_sender_logs_subject_and_text(caplog):
    """CORE-03 · case 02."""
    sender = ConsoleEmailSender("RistoApp <nao-responda@ristoapp.invalid>")

    with caplog.at_level(logging.INFO, logger="src.core.email"):
        await sender.send(_message())

    assert SUBJECT in caplog.text
    assert "Código 123456" in caplog.text


@pytest.mark.anyio
async def test_resend_sender_posts_the_message_with_the_api_key():
    """CORE-03 · case 03."""
    requests: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        return httpx.Response(200, json={"id": "abc"})

    sender = ResendEmailSender(
        "RistoApp <nao-responda@ristoapp.invalid>", API_KEY, transport=httpx.MockTransport(handler)
    )

    await sender.send(_message())

    assert len(requests) == 1
    request = requests[0]
    assert request.method == "POST"
    assert str(request.url) == RESEND_API_URL
    assert request.headers["Authorization"] == f"Bearer {API_KEY}"
    assert json.loads(request.content) == {
        "from": "RistoApp <nao-responda@ristoapp.invalid>",
        "to": [RECIPIENT],
        "subject": SUBJECT,
        "text": "Código 123456",
        "html": "<p>Código 123456</p>",
    }


@pytest.mark.anyio
async def test_resend_sender_omits_html_when_the_message_has_none():
    """CORE-03 · case 04."""
    bodies: list[dict] = []

    def handler(request: httpx.Request) -> httpx.Response:
        bodies.append(json.loads(request.content))
        return httpx.Response(200, json={"id": "abc"})

    sender = ResendEmailSender("RistoApp <a@ristoapp.invalid>", API_KEY, transport=httpx.MockTransport(handler))

    await sender.send(_message(html=None))

    assert "html" not in bodies[0]


@pytest.mark.anyio
async def test_resend_sender_raises_on_a_provider_error_without_leaking_data():
    """CORE-03 · case 05."""

    def handler(request: httpx.Request) -> httpx.Response:
        # The provider may repeat the recipient in its error body: it must not reach the exception
        return httpx.Response(422, json={"message": f"Invalid recipient {RECIPIENT}"})

    sender = ResendEmailSender("RistoApp <a@ristoapp.invalid>", API_KEY, transport=httpx.MockTransport(handler))

    with pytest.raises(EmailSendError) as exc_info:
        await sender.send(_message())

    text = str(exc_info.value)
    assert "422" in text
    assert RECIPIENT not in text
    assert SUBJECT not in text
    assert API_KEY not in text


@pytest.mark.anyio
async def test_resend_sender_raises_when_the_provider_is_unreachable():
    """CORE-03 · case 06."""

    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectTimeout(f"timed out reaching {request.url} for {RECIPIENT}", request=request)

    sender = ResendEmailSender("RistoApp <a@ristoapp.invalid>", API_KEY, transport=httpx.MockTransport(handler))

    with pytest.raises(EmailSendError) as exc_info:
        await sender.send(_message())

    text = str(exc_info.value)
    assert "unreachable: ConnectTimeout" in text
    assert RECIPIENT not in text
    assert exc_info.value.__cause__ is None


def test_factory_returns_one_memory_sender_per_process(factory_env):
    """CORE-03 · case 07."""
    factory_env("memory")

    first = get_email_sender()

    assert isinstance(first, MemoryEmailSender)
    assert get_email_sender() is first


def test_factory_returns_the_console_sender(factory_env):
    """CORE-03 · case 08."""
    factory_env("console")

    assert isinstance(get_email_sender(), ConsoleEmailSender)


def test_factory_returns_the_resend_sender_with_a_key(factory_env):
    """CORE-03 · case 09."""
    factory_env("resend", api_key="re_test_key_not_real_0123456789")

    assert isinstance(get_email_sender(), ResendEmailSender)


@pytest.mark.anyio
async def test_email_outbox_fixture_starts_empty_after_a_previous_send(email_outbox):
    """CORE-03 · case 10 (part 1: sends into the shared outbox)."""
    await get_email_sender().send(_message())

    assert len(email_outbox) == 1


def test_email_outbox_fixture_is_cleared_between_tests(email_outbox):
    """CORE-03 · case 10 (part 2: runs after part 1 in file order and sees an empty outbox)."""
    assert email_outbox == []


def test_secret_str_of_the_key_never_shows_in_the_settings_repr(factory_env):
    """CORE-03 §6.4: the API key never appears in the repr of the settings."""
    factory_env("resend", api_key="re_test_key_not_real_0123456789")

    settings = get_settings()

    assert isinstance(settings.RESEND_API_KEY, SecretStr)
    assert "re_test_key_not_real" not in repr(settings)


SUPPORT = "suporte@exemplo.com"


def _resend_capturing(bodies: list[dict]) -> ResendEmailSender:
    def handler(request: httpx.Request) -> httpx.Response:
        bodies.append(json.loads(request.content))
        return httpx.Response(200, json={"id": "abc"})

    return ResendEmailSender("RistoApp <a@ristoapp.invalid>", API_KEY, transport=httpx.MockTransport(handler))


@pytest.mark.anyio
async def test_resend_sender_sends_the_reply_to_as_a_list():
    """CORE-04 · case 16."""
    bodies: list[dict] = []

    await _resend_capturing(bodies).send(_message(reply_to=SUPPORT))

    assert bodies[0]["reply_to"] == [SUPPORT]


@pytest.mark.anyio
async def test_resend_sender_omits_reply_to_when_the_message_has_none():
    """CORE-04 · case 17 (the body stays as in CORE-03)."""
    bodies: list[dict] = []

    await _resend_capturing(bodies).send(_message())

    assert "reply_to" not in bodies[0]
    assert set(bodies[0]) == {"from", "to", "subject", "text", "html"}


@pytest.mark.anyio
async def test_console_sender_logs_the_reply_to(caplog):
    """CORE-04 · case 18."""
    sender = ConsoleEmailSender("RistoApp <nao-responda@ristoapp.invalid>")

    with caplog.at_level(logging.INFO, logger="src.core.email"):
        await sender.send(_message(reply_to=SUPPORT))

    assert f"reply_to={SUPPORT}" in caplog.text
