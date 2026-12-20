"""A builder of validated counts and ledger lines for the tests that read the consumption by cycle
(Stock-Count 39 and the stock context of the purchasing draft, Purchasing 02 Revision 2).

Counts are written straight into the database (execution, count item, round with its marker) and the
ledger lines between them with `add_movement`, in chronological order: a round's marker is the last
entry of the ledger when the count is made, as the validation takes it."""

import uuid
from datetime import UTC, datetime
from decimal import Decimal

from sqlalchemy import func, select

from src.modules.inventory.database.model import StockMovement
from src.modules.stock_count.database.model import StockCountItem, StockCountRound
from tests.modules.stock_count.conftest import completed


class CountWorld:
    def __init__(self, db_session, admin_a, make_execution, add_movement, at) -> None:
        self.db_session, self.admin_a, self.make_execution, self.add_movement, self.at = (
            db_session, admin_a, make_execution, add_movement, at,
        )  # fmt: skip

    async def marker(self) -> int:
        return await self.db_session.scalar(select(func.max(StockMovement.entry_number)))

    async def line(self, item, kind: str, grams, *, of=None):
        fields = {"movement_type": kind, "quantity": str(grams), "total_value": Decimal(str(grams)) / 100}
        if kind in ("count_consumption", "count_surplus"):
            fields |= {"origin": "stock_count", "reference_id": uuid.uuid4(), "reference_code": "CT-9999"}
        elif kind in ("waste", "stock_adjustment", "reversal"):
            fields["reason"] = "Planejado"
        if of is not None:
            fields["reversal_of_id"] = of.id
        return await self.add_movement(item, **fields)

    async def count(self, items, days: float, *, reverse: bool = False, excluded=(), company=None, user=None):
        """A completed count of the items, marked `days` after the origin of `at`, its marker the ledger's last entry."""
        user = user or self.admin_a
        columns = completed(user)
        if reverse:
            columns |= {
                "reversed_at": datetime.now(UTC), "reversed_by": user[0].id,
                "reversed_by_name": user[0].name, "reversal_reason": "Contagem errada",
            }  # fmt: skip
        execution = await self.make_execution(company, **columns)
        marker = await self.marker()
        for position, item in enumerate(items):
            gone = item in excluded
            row = StockCountItem(
                company_id=execution.company_id, execution_id=execution.id, item_id=item.id, position=position,
                item_name=item.name, category_name="Secos", kind=item.kind, unit=item.unit, base_unit=item.base_unit,
                status="excluded" if gone else "counted",
                **({"excluded_at": datetime.now(UTC), "excluded_by": user[0].id, "excluded_by_name": "x", "excluded_reason": "Fora"} if gone else {}),
            )  # fmt: skip
            self.db_session.add(row)
            await self.db_session.flush()
            self.db_session.add(
                StockCountRound(
                    company_id=execution.company_id, count_item_id=row.id, number=1, kind="initial", status="submitted",
                    reference_balance=Decimal(0), ledger_marker_start=0, ledger_marker_end=marker, marker_balance=Decimal(0),
                    marker_entry=marker, marked_at=self.at(days), submitted_at=self.at(days),
                )
            )  # fmt: skip
        await self.db_session.flush()
        return execution
