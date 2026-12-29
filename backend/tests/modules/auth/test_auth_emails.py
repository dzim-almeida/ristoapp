"""Auth 18: e-mails of the auth module (notice of a changed password) and the background sender."""

import logging
import re
import uuid
from datetime import UTC, datetime

import pytest

from src.core.config import get_settings
from src.core.email import EmailSendError
from src.core.email.layout import get_email_brand
from src.modules.auth import emails

pytestmark = pytest.mark.anyio


def test_notice_shows_the_changed_time_in_brasilia():
    """Auth 18 · case 17."""
    message = emails.password_changed_email(
        to="admin@restaurante-exemplo.com",
        name="Helena Martins",
        changed_at=datetime(2026, 12, 11, 13, 5, tzinfo=UTC),
    )

    assert "11/12/2026 às 10:05 (horário de Brasília)" in message.text
    assert message.to == "admin@restaurante-exemplo.com"
    assert message.subject == "Sua senha do RistoApp foi alterada"


def test_notice_greets_by_the_first_name():
    """Auth 18 · case 18."""
    message = emails.password_changed_email(
        to="a@b.com", name="Helena Martins", changed_at=datetime(2026, 12, 11, tzinfo=UTC)
    )

    assert message.text.startswith("Olá, Helena.")


def test_notice_escapes_the_name_in_the_html():
    """Auth 18 · case 19."""
    message = emails.password_changed_email(
        to="a@b.com", name="<script>alert(1)</script>", changed_at=datetime(2026, 12, 11, tzinfo=UTC)
    )

    assert message.html is not None
    assert "&lt;script&gt;" in message.html
    assert "<script>" not in message.html
    assert "<script>alert(1)</script>" in message.text  # plain text is not HTML


class FailingSender:
    async def send(self, message) -> None:
        raise EmailSendError("Email provider answered 503")


async def test_send_auth_email_logs_the_failure_without_raising(caplog):
    """Auth 18 · case 20."""
    user_id = uuid.uuid4()
    message = emails.password_changed_email(
        to="admin@restaurante-exemplo.com", name="Helena", changed_at=datetime(2026, 12, 11, tzinfo=UTC)
    )
    caplog.set_level(logging.DEBUG)
    auth_logger = logging.getLogger("src.modules.auth")
    auth_logger.addHandler(caplog.handler)
    try:
        await emails.send_auth_email(
            FailingSender(), message, user_id=user_id, failure_event="password_changed_notice_failed"
        )
    finally:
        auth_logger.removeHandler(caplog.handler)

    failures = [r for r in caplog.records if r.getMessage() == "password_changed_notice_failed"]
    assert [r.user_id for r in failures] == [str(user_id)]
    assert "admin@restaurante-exemplo.com" not in caplog.text


RESET_SUBJECT = "Código para redefinir sua senha — RistoApp"
NOT_REPLY = "Não responda"


def _preheader(html: str) -> str:
    hidden = re.search(r'<div style="display:none;[^"]*">([^<]*)</div>', html)
    assert hidden is not None
    return hidden.group(1)


def _body_text(text: str) -> str:
    """The text version without the layout footer."""
    return text.split("\n\n--\n", 1)[0]


def test_reset_code_is_highlighted_and_kept_out_of_the_subject_and_preheader():
    """CORE-04 · case 24."""
    message = emails.password_reset_code_email(to="admin@restaurante-exemplo.com", name="Helena Martins", code="482913")

    assert message.subject == RESET_SUBJECT
    assert message.to == "admin@restaurante-exemplo.com"
    assert message.html is not None
    assert re.search(r'<span style="[^"]*font-size:32px[^"]*">482913</span>', message.html)
    assert "\n\n482913\n\n" in message.text
    assert "482913" not in _preheader(message.html)
    assert "482913" not in message.subject


def test_reset_code_preheader_states_the_code_lifetime():
    """CORE-04 · case 25."""
    message = emails.password_reset_code_email(to="a@b.com", name="Helena", code="482913")

    assert message.html is not None
    assert _preheader(message.html) == "Use o código para criar uma nova senha. Ele vale por 15 minutos."
    assert _body_text(message.text) == (
        "Olá, Helena.\n\n"
        "Use este código para redefinir a senha da sua conta no RistoApp:\n\n"
        "482913\n\n"
        "Ele vale por 15 minutos e só pode ser usado uma vez.\n\n"
        "Se você não pediu a redefinição, ignore este e-mail: sua senha continua a mesma."
    )


def test_notice_preheader_has_the_brasilia_time_and_the_body_drops_do_not_reply():
    """CORE-04 · case 26."""
    message = emails.password_changed_email(
        to="a@b.com", name="Helena Martins", changed_at=datetime(2026, 12, 11, 13, 5, tzinfo=UTC)
    )

    assert message.html is not None
    assert _preheader(message.html) == "A senha da sua conta foi alterada em 11/12/2026 às 10:05."
    assert NOT_REPLY not in _body_text(message.text)
    assert _body_text(message.text) == (
        "Olá, Helena.\n\n"
        "A senha da sua conta no RistoApp foi alterada em 11/12/2026 às 10:05 (horário de Brasília).\n\n"
        "Se foi você, não precisa fazer nada.\n\n"
        "Se não foi você, fale com o suporte do RistoApp o quanto antes."
    )
    assert message.html.count(NOT_REPLY) == 1  # only in the footer


@pytest.fixture
def support_mailbox(monkeypatch):
    monkeypatch.setenv("EMAIL_REPLY_TO", "suporte@exemplo.com")
    get_settings.cache_clear()
    get_email_brand.cache_clear()
    yield "suporte@exemplo.com"
    get_settings.cache_clear()
    get_email_brand.cache_clear()


def test_both_emails_carry_the_reply_to_of_the_settings(support_mailbox):
    """CORE-04 · case 27."""
    notice = emails.password_changed_email(to="a@b.com", name="Helena", changed_at=datetime(2026, 12, 11, tzinfo=UTC))
    reset = emails.password_reset_code_email(to="a@b.com", name="Helena", code="482913")

    assert notice.reply_to == support_mailbox
    assert reset.reply_to == support_mailbox
    assert f"escreva para {support_mailbox}." in reset.text


def test_reset_code_escapes_the_name_in_the_html():
    """CORE-04 · case 28."""
    message = emails.password_reset_code_email(to="a@b.com", name="<script>alert(1)</script>", code="482913")

    assert message.html is not None
    assert "&lt;script&gt;" in message.html
    assert "<script>" not in message.html
