"""Auth 18: e-mails of the auth module (notice of a changed password) and the background sender."""

import logging
import uuid
from datetime import UTC, datetime

import pytest

from src.core.email import EmailSendError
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
