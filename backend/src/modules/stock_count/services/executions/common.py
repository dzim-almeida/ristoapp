"""Logger, statuses and small helpers shared by the execution use cases."""

import logging
import re
from datetime import UTC, datetime

from sqlalchemy.exc import IntegrityError

from src.modules.auth.public import CompanyRole, SecurityContext
from src.modules.stock_count.database.model import ExecutionStatus


# The package name, as before the split: the log records keep the same logger name
logger = logging.getLogger(__package__)

RESPONSIBLE_ROLES = (CompanyRole.ADMIN, CompanyRole.STOCKIST)
CARD_RESPONSIBLE_ROLES = (CompanyRole.ADMIN, CompanyRole.STOCKIST, CompanyRole.COOK)  # decision 189
RESULT_STATUSES = (ExecutionStatus.AWAITING_VALIDATION.value, ExecutionStatus.COMPLETED.value)
WORKING_STATUSES = (
    ExecutionStatus.DRAFT.value,
    ExecutionStatus.IN_PROGRESS.value,
    ExecutionStatus.AWAITING_VALIDATION.value,
)
_ITEM_FK = "fk_stock_count_items_item_id_inventory_items"
_CODE_SEARCH = re.compile(r"^(?:ct-?)?0*(\d{1,9})$", re.IGNORECASE)


def _log(event: str, ctx: SecurityContext, **extra: object) -> None:
    logger.info(event, extra={"company_id": str(ctx.company_id), "actor_id": str(ctx.user_id), **extra})


def _constraint(exc: IntegrityError) -> str | None:
    return getattr(getattr(exc.orig, "diag", None), "constraint_name", None)


def _now() -> datetime:
    return datetime.now(UTC)
