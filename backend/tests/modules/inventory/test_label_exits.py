"""get_label_exits: the line that took each used label out (Inventory 38 §10, cases 24 and 25)."""

import uuid

import pytest
from sqlalchemy import select

from src.modules.auth.public import CompanyRole, SecurityContext
from src.modules.inventory.public import LabelExitKind, get_label_exits, post_stock_count
from src.modules.inventory.database.model import StockLabelUse, StockLotPortion
from src.modules.inventory.schemas.lots import DiscardRequest
from src.modules.inventory.services import lots
from tests.modules.inventory.test_count_ledger_public import CUT, line, reference
from tests.modules.inventory.test_label_use_api import read, sauce  # noqa: F401
from tests.modules.inventory.test_lot_losses import loss, url
from tests.modules.inventory.conftest import error  # noqa: F401

pytestmark = pytest.mark.anyio


async def ids_of(session, lot, *numbers) -> list:
    rows = await session.scalars(
        select(StockLotPortion).where(StockLotPortion.lot_id == lot.id, StockLotPortion.number.in_(numbers)).order_by(StockLotPortion.number)
    )
    return [portion.id for portion in rows]


async def test_the_last_exit_of_each_label(client, as_admin, db_session, count_ctx, sauce, make_lot):  # noqa: F811
    """Case 24."""
    lot = await make_lot(sauce, code="OP-2026-200", quantity=2500, portions=(5, "500"), cost="0.0128")
    old = await make_lot(sauce, code="OP-2026-201", quantity=1000, portions=(2, "500"), cost="0.0128", expires_in=-1)
    assert (await read(client, as_admin, lot, 1)).status_code == 201
    assert (await client.post(url(lot), json=loss(2), headers=as_admin)).status_code == 200
    label3 = (await ids_of(db_session, lot, 3))[0]
    await post_stock_count(
        db_session, count_ctx, reference(), [line(sauce, missing_portions=(label3,))], reason="Contagem", cut_at=CUT
    )
    await lots.discard_lot(db_session, count_ctx, old.id, DiscardRequest(justification="Validade vencida na câmara"))
    use = await db_session.scalar(select(StockLabelUse).where(StockLabelUse.lot_id == lot.id))

    ids = await ids_of(db_session, lot, 1, 2, 3, 4) + await ids_of(db_session, old, 1)
    exits = await get_label_exits(db_session, count_ctx, ids)

    assert {portion_id: exit_.kind for portion_id, exit_ in exits.items()} == {
        ids[0]: LabelExitKind.READING, ids[1]: LabelExitKind.LOSS, ids[2]: LabelExitKind.COUNT, ids[4]: LabelExitKind.DISCARD,
    }  # fmt: skip
    assert exits[ids[0]].use_id == use.id and exits[ids[0]].movement_id == use.movement_id
    assert exits[ids[1]].use_id is None
    assert ids[3] not in exits  # still in stock


async def test_a_label_of_another_company_is_absent(client, as_admin, db_session, sauce, make_lot, company_b):  # noqa: F811
    """Case 25."""
    lot = await make_lot(sauce, code="OP-2026-202", quantity=1000, portions=(2, "500"))
    assert (await read(client, as_admin, lot, 1)).status_code == 201
    ids = await ids_of(db_session, lot, 1)

    other = await get_label_exits(db_session, SecurityContext(user_id=uuid.uuid4(), company_id=company_b.id, role=CompanyRole.ADMIN, name="B"), ids)

    assert other == {}
