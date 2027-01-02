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


# --- owner and admin protection (Team 06, ADR-002) --------------------------------------------


def owner_protected() -> AppError:
    return ForbiddenError(
        code="OWNER_PROTECTED",
        message="Só o próprio dono do restaurante pode alterar a conta dele.",
    )


def owner_only_action() -> AppError:
    return ForbiddenError(
        code="OWNER_ONLY_ACTION",
        message="Só o dono do restaurante pode cadastrar, promover ou alterar administradores.",
    )


def forbidden_role() -> AppError:
    # Same code and text as the auth refusal by the token role: here the database refuses
    return ForbiddenError(
        code="FORBIDDEN_ROLE", message="Operação não autorizada para o seu perfil de acesso."
    )


def member_already_verified() -> AppError:
    return ConflictError(
        code="MEMBER_ALREADY_VERIFIED",
        message=(
            "Este colaborador já acessou o sistema e não pode ser excluído. Desative o acesso dele."
        ),
    )
