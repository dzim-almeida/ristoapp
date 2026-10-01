# Error codes of the team module. Codes are stable (the frontend relies on
# them); messages are shown to the end user, hence PT-BR.
from src.core.errors import AppError, ConflictError


def member_already_exists() -> AppError:
    return ConflictError(
        code="MEMBER_ALREADY_EXISTS",
        message="Este e-mail já faz parte da sua equipe.",
        field="email",
    )


def email_already_registered() -> AppError:
    # Same code as the restaurant sign-up (Spec 04): the e-mail belongs to someone else
    return ConflictError(
        code="EMAIL_ALREADY_REGISTERED",
        message="Este e-mail já está em uso no RistoApp.",
        field="email",
    )
