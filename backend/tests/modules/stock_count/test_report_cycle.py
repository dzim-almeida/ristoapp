"""The cycle in the report of a count, the losses of the ledger and the sales without a
confirmed day (Stock-Count 30 §10, cases 25 to 29)."""

from decimal import Decimal

import pytest

from tests.modules.sales.conftest import make_posting  # noqa: F401
from tests.modules.stock_count.cycle_world import cmv_of
from tests.modules.stock_count.test_cmv_cycles_api import (  # noqa: F401
    beef,
    both,
    cheese,
    planned,
    salt,
)
from tests.modules.stock_count.test_reversal_api import counted, tomato  # noqa: F401
from tests.modules.stock_count.test_report_api import report_of, row_of

pytestmark = pytest.mark.anyio


async def test_the_report_of_a_closing_has_its_cycle(client, as_admin, planned):  # noqa: F811
    """Case 25: the same cycle as GET /cmv. Spec 33 · case 06."""
    first, second, third = planned["closings"]

    data = await report_of(client, as_admin, second)

    assert data["cycle_status"] == "closed"
    assert data["cycle"] == (await cmv_of(client, as_admin, 1, 8))["cycles"][0]
    assert data["cycle"]["total"] == "2400.00"
    assert {"stock_value", "stock_cmv_percent", "composition"} <= data["cycle"].keys()
    assert (await report_of(client, as_admin, third))["cycle"]["total"] == "1600.00"


async def test_the_other_statuses(client, as_admin, planned):  # noqa: F811
    """Case 26: a partial count, the first closing, and a closing that is incomplete."""
    first, _, _ = planned["closings"]
    partial = await report_of(client, as_admin, planned["partial"])
    opening = await report_of(client, as_admin, first)

    assert [(r["cycle_status"], r["cycle"]) for r in (partial, opening)] == [("not_a_closing", None), ("first_closing", None)]


async def test_an_incomplete_closing_has_no_cycle(client, as_admin, both):  # noqa: F811
    """Case 26: the second closing misses the cheese."""
    world = await both(late=False)

    data = await report_of(client, as_admin, world["closings"][1])

    assert (data["cycle_status"], data["cycle"]) == ("incomplete", None)


async def test_the_report_of_the_late_count(client, as_admin, both):  # noqa: F811
    """Case 27: the cycle of the closing the late count completes."""
    world = await both(late=True)

    data = await report_of(client, as_admin, world["late"])

    assert data["cycle_status"] == "closed"
    assert data["cycle"]["end"]["execution"]["code"] == world["closings"][1]["code"]
    assert data["cycle"]["total"] == "3000.00"


async def test_losses_of_the_ledger(client, as_admin, add_movement, tomato):  # noqa: F811
    """Case 28: the cook's loss, a discard and a manual loss are all `waste` lines of the window."""
    await counted(client, as_admin, tomato, "10")
    for reason in ("Estragou", "Validade vencida", "Perda do estoque"):
        await add_movement(
            tomato, movement_type="waste", quantity="-100", total_value=Decimal("-2.00"), unit_cost=Decimal("0.02"),
            average_cost_after=Decimal("0.02"), reason=reason,
        )  # fmt: skip
    second, _ = await counted(client, as_admin, tomato, "6")

    item = row_of(await report_of(client, as_admin, second), "Tomate")

    assert (item["losses"], item["losses_value"]) == ("0.300", "6.00")


async def test_a_closing_without_a_confirmed_day_is_not_compared(client, as_admin, tomato, make_posting):  # noqa: F811
    """Case 29, revised by Stock-Count 62: the only item of the company, so each count is a closing."""
    await counted(client, as_admin, tomato, "10")
    await make_posting()
    second, _ = await counted(client, as_admin, tomato, "7")

    item = row_of(await report_of(client, as_admin, second), "Tomate")

    assert (item["expected"], item["expected_value"], item["sales_gaps"]) == (None, None, ["sales_day_unconfirmed"])
