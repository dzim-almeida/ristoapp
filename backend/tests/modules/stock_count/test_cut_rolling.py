"""The cut at the finalization and the roll of the measurement to it (Stock-Count 51 §10, cases 26 to 29).

The rolling needs no new calculation: the difference of an item is `measurement − balance at the marker`, written
dated at the cut. The balance at the cut is then the sum of the ledger lines dated up to the cut."""

from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest
from sqlalchemy import func, select

from src.modules.inventory.database.model import StockMovement
from tests.modules.stock_count.conftest import error, send_cards, unit
from tests.modules.stock_count.test_card_access_api import items_of
from tests.modules.stock_count.test_cmv_complete_count_api import complete_count
from tests.modules.stock_count.test_count_markers_api import live
from tests.modules.stock_count.write_off_helpers import (  # noqa: F401
    EXECUTIONS_URL,
    buy,
    count_lines,
    measured,
    pendings,
    tomato,
    validate,
)

pytestmark = pytest.mark.anyio


def _parse(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


async def balance_at(db_session, item, at) -> Decimal:
    """What the ledger says at the date of the fact (`effective_at`)."""
    stmt = select(func.coalesce(func.sum(StockMovement.quantity), 0)).where(
        StockMovement.item_id == item.id, StockMovement.effective_at <= at
    )
    return await db_session.scalar(stmt.execution_options(populate_existing=True))


async def start_card_count(client, headers):
    """A complete count with one card (the group of the tomato): returns the execution and its only item."""
    execution = (await complete_count(client, headers)).json()["data"]
    [row] = await items_of(client, headers, execution)
    return execution, row


async def finalize(client, headers, execution):
    response = await client.post(f"{EXECUTIONS_URL}/{execution['id']}/submit", headers=headers)
    assert response.status_code == 200, response.text
    return response.json()["data"]


async def measured_early(client, headers, db_session, execution, row, kilos: str):
    """Measure and send the card at the start; returns the moment of the marker."""
    await measured(client, headers, execution, row, unit(kilos, "kg"))
    marked_at = (await live(db_session, row)).marked_at
    await send_cards(client, headers, execution)
    return marked_at


async def test_a_raw_item_sent_early_is_rolled_by_the_entries_up_to_the_cut(
    client, as_admin, db_session, tomato, buy  # noqa: F811
):
    """Case 26: marker 10 kg, measured 8 kg, a 5 kg entry after the marker, finalization later: 13 kg at the cut."""
    execution, row = await start_card_count(client, as_admin)
    await measured_early(client, as_admin, db_session, execution, row, "8")
    await buy(tomato, 5000, datetime.now(UTC))  # after the marker, before the cut
    cut = (await finalize(client, as_admin, execution))["cut_at"]

    response = await validate(client, as_admin, execution)

    assert response.status_code == 200, response.text
    [line] = await count_lines(db_session, tomato)
    assert line.quantity == Decimal(-2000)
    assert await balance_at(db_session, tomato, line.effective_at) == Decimal(13000)
    assert line.effective_at.isoformat().replace("+00:00", "Z")[:19] == cut[:19]


async def test_an_entry_posted_after_the_finalization_with_a_date_before_the_cut_enters_the_roll(
    client, as_admin, db_session, tomato, buy  # noqa: F811
):
    """Case 27 (decision 130)."""
    execution, row = await start_card_count(client, as_admin)
    marked_at = await measured_early(client, as_admin, db_session, execution, row, "8")
    cut = _parse((await finalize(client, as_admin, execution))["cut_at"])
    await buy(tomato, 5000, marked_at + (cut - marked_at) / 2)  # entered after the finalization, dated before the cut

    response = await validate(client, as_admin, execution)

    assert response.status_code == 200, response.text
    [line] = await count_lines(db_session, tomato)
    assert await balance_at(db_session, tomato, line.effective_at) == Decimal(13000)


async def test_a_loss_between_the_marker_and_the_validation_still_asks_for_a_recount(
    client, as_admin, db_session, tomato, add_movement  # noqa: F811
):
    """Case 28: decision 109 does not change (`unexplained_line`)."""
    execution, row = await start_card_count(client, as_admin)
    await measured_early(client, as_admin, db_session, execution, row, "8")
    await add_movement(tomato, movement_type="stock_adjustment", quantity="-2000", reason="Perda", input_unit="g")
    await finalize(client, as_admin, execution)

    [pending] = (await pendings(client, as_admin, execution))["required"]
    response = await validate(client, as_admin, execution)

    assert (pending["kind"], pending["reason"], pending["item"]["name"]) == ("recount", "unexplained_line", "Tomate")
    assert (response.status_code, error(response)["code"]) == (409, "VALIDATION_PENDINGS")
    assert await count_lines(db_session, tomato) == []


async def test_a_recount_after_the_finalization_is_rolled_back_to_the_cut(
    client, as_admin, db_session, tomato, buy  # noqa: F811
):
    """Case 29: the entry dated after the cut is in the marker of the recount and out of the balance at the cut."""
    execution, row = await start_card_count(client, as_admin)
    await measured_early(client, as_admin, db_session, execution, row, "8")
    await buy(tomato, 5000, datetime.now(UTC))
    first = await finalize(client, as_admin, execution)
    cut = _parse(first["cut_at"])
    await buy(tomato, 1000, cut + timedelta(seconds=1))  # dated after the cut; the marker of the recount sees it
    current = (await client.get(f"{EXECUTIONS_URL}/{execution['id']}/items/{row['id']}", headers=as_admin)).json()["data"]
    recount = await client.post(
        f"{EXECUTIONS_URL}/{execution['id']}/items/{row['id']}/recount",
        json={"version": current["version"], "reason": "Conferir de novo"},
        headers=as_admin,
    )
    assert recount.status_code == 200, recount.text
    await measured(client, as_admin, execution, recount.json()["data"], unit("14", "kg"))
    await send_cards(client, as_admin, execution)
    second = await finalize(client, as_admin, execution)
    warnings = (await pendings(client, as_admin, execution))["warnings"]

    response = await validate(client, as_admin, execution)

    assert response.status_code == 200, response.text
    assert second["cut_at"] == first["cut_at"]
    [line] = await count_lines(db_session, tomato)
    assert line.quantity == Decimal(-2000)  # 14 kg measured against the 16 kg of the new marker
    assert await balance_at(db_session, tomato, cut) == Decimal(13000)  # 14 kg measured − 1 kg after the cut
    assert "recounted_after_cut" not in {warning["kind"] for warning in warnings}
