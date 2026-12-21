"""Who may act on an execution (decision 13), shared by the API and the tests (Stock-Count 04 §6.3)."""

from src.modules.auth.public import CompanyRole, SecurityContext
from src.modules.stock_count import errors
from src.modules.stock_count.database.model import StockCountExecution, StockCountExecutionGroup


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


def is_cook(ctx: SecurityContext) -> bool:
    return ctx.role == CompanyRole.COOK


def require_card_responsible(
    card: StockCountExecutionGroup | None, execution: StockCountExecution, ctx: SecurityContext
) -> None:
    """Measure (decision 189): only the card's responsible, the admin included (he assumes the card first,
    Stock-Count 51). An item without a card keeps the execution rule (decision 12)."""
    if card is None:
        require_responsible(execution, ctx)
    elif card.responsible_id != ctx.user_id:
        raise errors.card_not_yours()


def require_can_read_card(card: StockCountExecutionGroup | None, ctx: SecurityContext) -> None:
    """Read an item or a card: the cook only his own (decision 190); admin and stockist every one (191)."""
    if is_cook(ctx) and (card is None or card.responsible_id != ctx.user_id):
        raise errors.card_not_yours()


def require_can_submit_card(card: StockCountExecutionGroup, ctx: SecurityContext) -> None:
    """Submit a card (decisions 194 and 196): its responsible, or an admin in his place."""
    if not (is_admin(ctx) or card.responsible_id == ctx.user_id):
        raise errors.card_not_yours()
