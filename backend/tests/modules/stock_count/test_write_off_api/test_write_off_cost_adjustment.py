"""An open count meets a cost adjustment (Inventory 60 §10, case 21; acordo da unidade e do custo, decision 10)."""

from decimal import Decimal

import pytest

from tests.modules.stock_count.conftest import start_count, unit
from tests.modules.stock_count.test_count_markers_api import submit
from tests.modules.stock_count.write_off_helpers import (  # noqa: F401
    count_lines,
    measured,
    pendings,
    tomato,
    validate,
)

pytestmark = pytest.mark.anyio

ITEMS_URL = "/api/v1/inventory/items"


async def test_an_adjustment_during_the_count_needs_no_recount(client, as_admin, db_session, tomato):
    """Case 21: no recount; the shortage leaves at the adjusted cost."""
    execution, [item] = await start_count(client, as_admin, [tomato])
    await measured(client, as_admin, execution, item, unit("7", "kg"))
    adjusted = await client.post(
        f"{ITEMS_URL}/{tomato.id}/cost-adjustment",
        json={"unit_cost": "30.00", "reason": "Preço da nota digitado errado"},
        headers=as_admin,
    )
    assert adjusted.status_code == 200, adjusted.text
    await submit(client, as_admin, execution)

    seen = await pendings(client, as_admin, execution)
    response = await validate(client, as_admin, execution)

    assert seen["required"] == []
    assert response.status_code == 200, response.text
    [line] = await count_lines(db_session, tomato)
    assert (line.movement_type, line.quantity, line.total_value) == ("count_consumption", Decimal(-3000), Decimal("-90.00"))
