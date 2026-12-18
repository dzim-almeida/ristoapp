# Error codes of the purchasing module. Codes are stable (the frontend relies on them);
# messages are shown to the end user, hence PT-BR. Factories enter with the specs that use them.
from src.core.errors import AppError, ForbiddenError


def forbidden_role() -> AppError:
    """A role rule that depends on the state (Purchasing 04: cancel the receipt of a received item).
    Same meaning, same code as the auth one (api-contract.md §5.2)."""
    return ForbiddenError(code="FORBIDDEN_ROLE", message="Operação não autorizada para o seu perfil de acesso.")
