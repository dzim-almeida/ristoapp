"""The CMV % of a cycle (count decision 147): kept, switched off, until the sales module comes back.

The rounding is the one of every other percent of the module (`divergence.py`, `report.py`): half up.
"""

import uuid
from datetime import UTC, datetime
from decimal import Decimal
from types import SimpleNamespace

import pytest

from src.modules.stock_count.services import cmv
from src.modules.stock_count.services.cmv import ClosingInfo, Cycle, ItemCycle, Parts

pytestmark = pytest.mark.anyio


def _cycle(total: Decimal) -> Cycle:
    start = ClosingInfo(uuid.uuid4(), "CT-0001", datetime(2026, 11, 2, 15, tzinfo=UTC), True, None, None)
    end = ClosingInfo(uuid.uuid4(), "CT-0002", datetime(2026, 11, 9, 15, tzinfo=UTC), True, None, None)
    item = ItemCycle(item_id=uuid.uuid4(), opening=total, entries=Decimal(0), closing=Decimal(0), parts=Parts())
    return Cycle(start=start, end=end, items={item.item_id: item})


async def test_the_cmv_percent_rounds_half_up_like_the_rest_of_the_module(monkeypatch):
    async def sales_summaries(session, ctx, windows, *, item_ids=None):
        return {None: SimpleNamespace(revenue=Decimal("8.00"))}

    monkeypatch.setattr(cmv, "SALES_COMPARISON_ENABLED", True)
    monkeypatch.setattr(cmv, "get_sales_summaries", sales_summaries)

    # R$ 0,01 over R$ 8,00 is 0.125%: half up gives 0.13 (half even would give 0.12)
    revenue, percent = await cmv._revenue(None, None, _cycle(Decimal("0.01")))

    assert (revenue, percent) == (Decimal("8.00"), Decimal("0.13"))
