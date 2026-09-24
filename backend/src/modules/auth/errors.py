# Error codes of the auth module. Codes are stable (the frontend relies on
# them); messages are shown to the end user, hence PT-BR.
from src.core.errors import AppError, ConflictError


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
