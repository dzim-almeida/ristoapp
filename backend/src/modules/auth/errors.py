# Error codes of the auth module. Codes are stable (the frontend relies on
# them); messages are shown to the end user, hence PT-BR.
from datetime import UTC, datetime
from math import ceil

from fastapi import status

from src.core.errors import AppError, ConflictError, ForbiddenError, UnauthorizedError
from src.core.schemas import ErrorDetail


def email_already_registered() -> AppError:
    return ConflictError(
        code="EMAIL_ALREADY_REGISTERED",
        message="Este e-mail já está cadastrado.",
        field="email",
    )


def cnpj_already_registered() -> AppError:
    return ConflictError(
        code="CNPJ_ALREADY_REGISTERED",
        message="Este CNPJ já está cadastrado. Se o restaurante é seu, fale com o suporte.",
        field="cnpj",
    )


def invalid_credentials() -> AppError:
    # field stays null on purpose: pointing at e-mail or password would reveal which one is wrong
    return UnauthorizedError(code="INVALID_CREDENTIALS", message="E-mail ou senha incorretos.")


def login_blocked(locked_until: datetime) -> AppError:
    # Same body for an existing and an unknown e-mail: nothing here depends on the account
    until = locked_until.astimezone(UTC)  # read from the database, it may have another offset
    minutes = max(1, ceil((until - datetime.now(UTC)).total_seconds() / 60))
    unit = "minuto" if minutes == 1 else "minutos"
    return AppError(
        status_code=status.HTTP_423_LOCKED,
        code="LOGIN_BLOCKED",
        message=f"Muitas tentativas com senha incorreta. Tente de novo em {minutes} {unit}.",
        details=[ErrorDetail(field="locked_until", message=until.isoformat())],
    )


def account_disabled() -> AppError:
    return ForbiddenError(
        code="ACCOUNT_DISABLED", message="Sua conta está desativada. Fale com o suporte."
    )


def no_active_company() -> AppError:
    return ForbiddenError(
        code="NO_ACTIVE_COMPANY",
        message=(
            "Seu acesso não está vinculado a nenhum restaurante ativo. "
            "Fale com o administrador do restaurante."
        ),
    )


def session_invalid() -> AppError:
    return UnauthorizedError(
        code="SESSION_INVALID", message="Sua sessão expirou. Faça login novamente."
    )


def refresh_race() -> AppError:
    return ConflictError(
        code="REFRESH_RACE", message="A sessão foi renovada em outra aba. Tente novamente."
    )


def origin_not_allowed() -> AppError:
    return ForbiddenError(code="ORIGIN_NOT_ALLOWED", message="Origem da requisição não permitida.")


def access_token_invalid() -> AppError:
    # A single 401 for missing, malformed, expired or tampered tokens: the
    # frontend reacts the same way to all of them (it tries the refresh).
    return UnauthorizedError(
        code="ACCESS_TOKEN_INVALID",
        message="Sessão inválida ou expirada.",
        headers={"WWW-Authenticate": "Bearer"},
    )


def forbidden_role() -> AppError:
    # 403 never triggers a refresh: a new token would not change the role
    return ForbiddenError(
        code="FORBIDDEN_ROLE", message="Operação não autorizada para o seu perfil de acesso."
    )


# --- login step (Spec 14 §6.5) ----------------------------------------------------------------


def temporary_password_expired() -> AppError:
    return ForbiddenError(
        code="TEMPORARY_PASSWORD_EXPIRED",
        message="Sua senha provisória expirou. Peça uma nova ao administrador do restaurante.",
    )


def step_token_invalid() -> AppError:
    # One answer for every reason (expired, reused, password reissued, user deleted):
    # the frontend sends the user back to the login, where the right message shows up
    return UnauthorizedError(
        code="STEP_TOKEN_INVALID", message="Sua etapa de acesso expirou. Entre novamente."
    )


def password_reused() -> AppError:
    return AppError(
        status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
        code="PASSWORD_REUSED",
        message="A nova senha precisa ser diferente da senha provisória.",
        field="new_password",
    )


# --- own password change (Auth 18) -----------------------------------------------------------


def invalid_current_password() -> AppError:
    return AppError(
        status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
        code="INVALID_PASSWORD",
        message="Senha atual incorreta.",
        field="current_password",
    )


def password_same_as_current() -> AppError:
    # Same code as the first access (Spec 14); the message names the current password
    return AppError(
        status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
        code="PASSWORD_REUSED",
        message="A nova senha precisa ser diferente da senha atual.",
        field="new_password",
    )


# --- password reset (Auth 19) ------------------------------------------------------------------


def reset_code_invalid() -> AppError:
    # One answer for every reason (no code, wrong, expired, exhausted, not an admin):
    # it must not tell which e-mails belong to an admin (agreement 3.5)
    return AppError(
        status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
        code="RESET_CODE_INVALID",
        message="Código inválido ou vencido. Peça um novo código.",
        field="code",
    )


def reset_step_invalid() -> AppError:
    # Same code as the first-access step (Spec 14); the screen sends the user back to step 1
    return UnauthorizedError(
        code="STEP_TOKEN_INVALID",
        message="O prazo para criar a nova senha terminou. Peça um novo código.",
    )
