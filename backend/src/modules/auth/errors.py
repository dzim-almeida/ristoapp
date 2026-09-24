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
