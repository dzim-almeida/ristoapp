"""E-mails of the auth module (Auth 18 and 19), in the shared layout (CORE-04).
Text shown to the user in PT-BR."""

import logging
import uuid
from datetime import datetime, timedelta, timezone

from src.core.email import (
    EmailMessage,
    EmailSender,
    EmailSendError,
    Highlight,
    Paragraph,
    compose_email,
)
from src.modules.auth.constants import PASSWORD_RESET_CODE_TTL_MINUTES

logger = logging.getLogger(__name__)

# Brazil has no daylight saving time since 2019: a fixed offset needs no tz database
BRASILIA = timezone(timedelta(hours=-3))


def _first_name(name: str) -> str:
    return name.split()[0] if name.strip() else name


def password_changed_email(*, to: str, name: str, changed_at: datetime) -> EmailMessage:
    local = changed_at.astimezone(BRASILIA)
    when = f"{local:%d/%m/%Y} às {local:%H:%M}"
    first = _first_name(name)
    return compose_email(
        to=to,
        subject="Sua senha do RistoApp foi alterada",
        preheader=f"A senha da sua conta foi alterada em {when}.",
        blocks=[
            Paragraph(f"Olá, {first}."),
            Paragraph(f"A senha da sua conta no RistoApp foi alterada em {when} (horário de Brasília)."),
            Paragraph("Se foi você, não precisa fazer nada."),
            Paragraph("Se não foi você, fale com o suporte do RistoApp o quanto antes."),
        ],
    )


def password_reset_code_email(*, to: str, name: str, code: str) -> EmailMessage:
    """Neither the subject nor the preheader carries the code: phones show both on the
    lock screen (L11)."""
    first = _first_name(name)
    return compose_email(
        to=to,
        subject="Código para redefinir sua senha — RistoApp",
        preheader=(
            f"Use o código para criar uma nova senha. Ele vale por {PASSWORD_RESET_CODE_TTL_MINUTES} minutos."
        ),
        blocks=[
            Paragraph(f"Olá, {first}."),
            Paragraph("Use este código para redefinir a senha da sua conta no RistoApp:"),
            Highlight(code),
            Paragraph(f"Ele vale por {PASSWORD_RESET_CODE_TTL_MINUTES} minutos e só pode ser usado uma vez."),
            Paragraph(
                "Se você não pediu a redefinição, ignore este e-mail: sua senha continua a mesma.", muted=True
            ),
        ],
    )


async def send_auth_email(
    sender: EmailSender, message: EmailMessage, *, user_id: uuid.UUID, failure_event: str
) -> None:
    """Background task: a provider failure is logged, never raised (agreement 3.4)."""
    try:
        await sender.send(message)
    except EmailSendError as exc:
        logger.warning(failure_event, extra={"user_id": str(user_id), "reason": str(exc)})
