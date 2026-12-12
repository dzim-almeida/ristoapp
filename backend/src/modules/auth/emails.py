"""E-mails of the auth module (Auth 18 and 19). Text shown to the user in PT-BR."""

import html
import logging
import uuid
from datetime import datetime, timedelta, timezone

from src.core.email import EmailMessage, EmailSender, EmailSendError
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
    lines = [
        f"Olá, {first}.",
        f"A senha da sua conta no RistoApp foi alterada em {when} (horário de Brasília).",
        "Se foi você, não precisa fazer nada.",
        "Se não foi você, fale com o suporte do RistoApp o quanto antes.",
        "Este é um e-mail automático. Não responda.",
    ]
    return EmailMessage(
        to=to,
        subject="Sua senha do RistoApp foi alterada",
        text="\n\n".join(lines),
        html="".join(f"<p>{html.escape(line)}</p>" for line in lines),
    )


def password_reset_code_email(*, to: str, name: str, code: str) -> EmailMessage:
    """The subject never carries the code: phones show it on the lock screen (L11)."""
    first = _first_name(name)
    before = [
        f"Olá, {first}.",
        "Use este código para redefinir a senha da sua conta no RistoApp:",
    ]
    after = [
        f"Ele vale por {PASSWORD_RESET_CODE_TTL_MINUTES} minutos e só pode ser usado uma vez.",
        "Se você não pediu a redefinição, ignore este e-mail: sua senha continua a mesma.",
        "Este é um e-mail automático. Não responda.",
    ]
    # The code is digits only (generated here): it needs no escaping
    code_html = f'<p style="font-size:28px;font-weight:700;letter-spacing:6px">{code}</p>'
    return EmailMessage(
        to=to,
        subject="Código para redefinir sua senha — RistoApp",
        text="\n\n".join([*before, code, *after]),
        html="".join(
            [
                *(f"<p>{html.escape(line)}</p>" for line in before),
                code_html,
                *(f"<p>{html.escape(line)}</p>" for line in after),
            ]
        ),
    )


async def send_auth_email(
    sender: EmailSender, message: EmailMessage, *, user_id: uuid.UUID, failure_event: str
) -> None:
    """Background task: a provider failure is logged, never raised (agreement 3.4)."""
    try:
        await sender.send(message)
    except EmailSendError as exc:
        logger.warning(failure_event, extra={"user_id": str(user_id), "reason": str(exc)})
