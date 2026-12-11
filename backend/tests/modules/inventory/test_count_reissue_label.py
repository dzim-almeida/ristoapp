"""CountLotLine.reissue_label: the pot gets a new label after the count (Inventory 38 §10, cases 21 to 23)."""

from decimal import Decimal

import pytest

from src.modules.inventory.public import CountLotLine
from tests.modules.inventory.conftest import assert_lot_invariants
from tests.modules.inventory.test_count_ledger_public import (
    labels,
    line,
    lot_balance,
    lines_of,
    post,
    reference,
    sauce,  # noqa: F401
)
from tests.modules.inventory.test_count_ledger_reversal import reverse

pytestmark = pytest.mark.anyio


async def counted_pot(db_session, count_ctx, sauce, make_lot, *, reissue: bool):  # noqa: F811
    lot = await make_lot(sauce, code="OP-2026-001", quantity=2000)
    ref = reference()
    await post(db_session, count_ctx, line(sauce, lots=(CountLotLine(lot.id, Decimal(1000), reissue_label=reissue),)), ref=ref)
    return lot, ref


async def test_the_pot_label_waits_for_its_print(db_session, count_ctx, sauce, make_lot):  # noqa: F811
    """Case 21: weighed 3 kg against 2 kg."""
    lot, _ = await counted_pot(db_session, count_ctx, sauce, make_lot, reissue=True)

    [surplus] = await lines_of(db_session, sauce)
    assert (surplus.movement_type, surplus.quantity) == ("count_surplus", Decimal(1000))
    assert (await lot_balance(db_session, lot), await labels(db_session, lot)) == (Decimal(3000), {1: "label_pending"})
    await assert_lot_invariants(db_session, sauce)


async def test_without_the_flag_the_label_stays(db_session, count_ctx, sauce, make_lot):  # noqa: F811
    """Case 22."""
    lot, _ = await counted_pot(db_session, count_ctx, sauce, make_lot, reissue=False)

    assert await labels(db_session, lot) == {1: "stored"}


async def test_reversing_the_count_brings_the_label_back(db_session, count_ctx, sauce, make_lot):  # noqa: F811
    """Case 23."""
    lot, ref = await counted_pot(db_session, count_ctx, sauce, make_lot, reissue=True)

    await reverse(db_session, count_ctx, ref, sauce)

    assert (await lot_balance(db_session, lot), await labels(db_session, lot)) == (Decimal(2000), {1: "stored"})
    await assert_lot_invariants(db_session, sauce)
