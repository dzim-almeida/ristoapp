"""Who may act on an execution (decision 13), shared by the API and the tests (Stock-Count 04 §6.3)."""

from src.modules.auth.public import CompanyRole, SecurityContext
from src.modules.stock_count import errors
from src.modules.stock_count.database.model import StockCountExecution


def is_admin(ctx: SecurityContext) -> bool:
    return ctx.role == CompanyRole.ADMIN


def is_responsible(execution: StockCountExecution, ctx: SecurityContext) -> bool:
    return execution.responsible_id == ctx.user_id


def require_responsible_or_admin(execution: StockCountExecution, ctx: SecurityContext) -> None:
    """Start and submit: the responsible, or an admin."""
    if not (is_admin(ctx) or is_responsible(execution, ctx)):
        raise errors.not_responsible()


def require_responsible(execution: StockCountExecution, ctx: SecurityContext) -> None:
    """Measure: only the effective responsible, the admin included (decision 12: assume first)."""
    if not is_responsible(execution, ctx):
        raise errors.not_responsible()


def require_can_cancel(execution: StockCountExecution, ctx: SecurityContext) -> None:
    """The admin cancels any execution; the stockist only the ones he is responsible for (decision 25)."""
    if not (is_admin(ctx) or is_responsible(execution, ctx)):
        raise errors.execution_action_forbidden()
