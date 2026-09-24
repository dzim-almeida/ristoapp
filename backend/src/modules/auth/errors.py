# Error codes of the auth module. Codes are stable (the frontend relies on
# them); messages are shown to the end user, hence PT-BR.
from src.core.errors import AppError, ConflictError, ForbiddenError, UnauthorizedError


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
