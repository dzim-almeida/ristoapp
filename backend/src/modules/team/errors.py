# Error codes of the team module. Codes are stable (the frontend relies on
# them); messages are shown to the end user, hence PT-BR.
from src.core.errors import AppError, ConflictError, ForbiddenError, NotFoundError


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


# --- member lifecycle (Team 03) ---------------------------------------------------------------


def member_not_found() -> AppError:
    # Also for a member of another company: nothing about it is revealed
    return NotFoundError(code="MEMBER_NOT_FOUND", message="Colaborador não encontrado.")


def cannot_modify_self() -> AppError:
    return ForbiddenError(
        code="CANNOT_MODIFY_SELF",
        message="Você não pode alterar o próprio acesso. Peça a outro administrador.",
    )


def last_admin_cannot_be_removed() -> AppError:
    return ConflictError(
        code="LAST_ADMIN_CANNOT_BE_REMOVED",
        message="A equipe precisa de pelo menos um administrador ativo.",
    )


def member_already_verified() -> AppError:
    return ConflictError(
        code="MEMBER_ALREADY_VERIFIED",
        message=(
            "Este colaborador já acessou o sistema e não pode ser excluído. Desative o acesso dele."
        ),
    )
