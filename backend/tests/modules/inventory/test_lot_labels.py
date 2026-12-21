"""Labels and prints of a lot (Inventory 19 · cases 01 to 14; decisions 74, 77 and 80)."""

import uuid
from datetime import datetime
from decimal import Decimal

import pytest
from sqlalchemy import select

from src.modules.inventory.database.model import StockLot, StockLotLabelPrint, StockLotPortion
from tests.modules.inventory.conftest import error

pytestmark = pytest.mark.anyio

URL = "/api/v1/inventory/lots"


@pytest.fixture
async def molho(make_item):
    return await make_item(name="Molho de Tomate Base", kind="semi_prepared", base_unit="ml", unit="l")


@pytest.fixture
async def lot(molho, make_lot):
    """OP-2026-084: 9.5 L in 4 portions of 2 L and a remainder of 1.5 L."""
    return await make_lot(molho, code="OP-2026-084", quantity=9500, portions=(4, "2000"))


async def _portion(db_session, lot: StockLot, number: int) -> StockLotPortion:
    return await db_session.scalar(select(StockLotPortion).where(StockLotPortion.lot_id == lot.id, StockLotPortion.number == number))


@pytest.fixture
def print_labels(client, as_admin):
    async def post(lot: StockLot, *portion_ids, headers=None):
        body = {"portion_ids": [str(portion_id) for portion_id in portion_ids]}
        return await client.post(f"{URL}/{lot.id}/label-prints", json=body, headers=headers or as_admin)

    return post


async def test_labels_of_a_portioned_lot(client, as_admin, lot):
    """Inventory 19 · case 01."""
    data = (await client.get(f"{URL}/{lot.id}/labels", headers=as_admin)).json()["data"]

    assert (data["code"], data["item_name"], data["unit"], data["lot_quantity"], data["responsible_name"]) == (
        "OP-2026-084",
        "Molho de Tomate Base",
        "l",
        "9.500",
        "Admin A",
    )
    assert (data["conservation_mode_name"], data["temperature_range"]) == ("Refrigerado Lotes", "até 4 °C")
    assert data["produced_at"] and data["expires_at"]
    assert [(label["portion_number"], label["label"], label["quantity"], label["status"]) for label in data["labels"]] == [
        (1, "Porção 1 de 4", "2.000", "stored"),
        (2, "Porção 2 de 4", "2.000", "stored"),
        (3, "Porção 3 de 4", "2.000", "stored"),
        (4, "Porção 4 de 4", "2.000", "stored"),
        (5, "Restante", "1.500", "stored"),
    ]
    assert "company" not in str(data).lower()  # the trade name comes from the session (decision 91)


async def test_whole_lot_has_one_label(client, as_admin, molho, make_lot):
    """Inventory 19 · case 02."""
    whole = await make_lot(molho, code="OP-2026-079", quantity=5000)

    data = (await client.get(f"{URL}/{whole.id}/labels", headers=as_admin)).json()["data"]

    assert [(label["label"], label["quantity"]) for label in data["labels"]] == [("Lote inteiro", "5.000")]


async def test_printing_two_portions_records_two_lines(db_session, client, as_admin, print_labels, lot):
    """Inventory 19 · case 03."""
    first, second = await _portion(db_session, lot, 1), await _portion(db_session, lot, 2)

    response = await print_labels(lot, first.id, second.id)
    again = await print_labels(lot, first.id)

    assert response.status_code == 201
    assert [label["portion_number"] for label in response.json()["data"]["labels"]] == [1, 2]
    labels = (await client.get(f"{URL}/{lot.id}/labels", headers=as_admin)).json()["data"]["labels"]
    assert [(label["print_count"], label["last_printed_by_name"]) for label in labels[:3]] == [
        (2, "Admin A"),
        (1, "Admin A"),
        (0, None),
    ]
    assert again.json()["data"]["labels"][0]["last_printed_at"]
    count = await db_session.scalar(select(StockLotLabelPrint.id).where(StockLotLabelPrint.portion_id == first.id).limit(1))
    assert count is not None


async def test_reprinting_keeps_the_lot_dates(db_session, client, as_admin, print_labels, lot):
    """Inventory 19 · case 04."""
    before = (await client.get(f"{URL}/{lot.id}/labels", headers=as_admin)).json()["data"]

    after = (await print_labels(lot, (await _portion(db_session, lot, 1)).id)).json()["data"]

    # Compare instants, not strings: once the print commits, the lot is reloaded from the
    # database, and its offset follows the session time zone ("Z" vs "-03:00", same instant).
    dates = ("produced_at", "expires_at")
    assert [datetime.fromisoformat(after[key]) for key in dates] == [datetime.fromisoformat(before[key]) for key in dates]


async def test_expired_lot_does_not_print(db_session, print_labels, molho, make_lot):
    """Inventory 19 · case 05."""
    old = await make_lot(molho, code="OP-2026-050", quantity=1000, expires_in=-1, produced_ago=80)

    response = await print_labels(old, (await _portion(db_session, old, 1)).id)

    assert (response.status_code, error(response)["code"], error(response)["message"]) == (
        409,
        "LOT_EXPIRED",
        "Lote vencido: não imprime etiqueta nova.",
    )


async def test_depleted_lot_does_not_print(db_session, print_labels, molho, make_lot):
    """Inventory 19 · case 06."""
    empty = await make_lot(molho, code="OP-2026-051", quantity=1000)
    empty.balance = Decimal(0)
    await db_session.flush()

    response = await print_labels(empty, (await _portion(db_session, empty, 1)).id)

    assert (response.status_code, error(response)["code"]) == (409, "LOT_DEPLETED")


@pytest.mark.parametrize("status", ["used", "replaced"])
async def test_used_or_replaced_portion_does_not_print(db_session, print_labels, lot, status):
    """Inventory 19 · cases 07 and 08."""
    portion = await _portion(db_session, lot, 1)
    portion.status = status
    await db_session.flush()

    response = await print_labels(lot, portion.id)

    assert (response.status_code, error(response)["code"], error(response)["message"]) == (
        409,
        "PORTION_NOT_PRINTABLE",
        "Esta porção não está mais no estoque.",
    )


async def test_printing_a_pending_leftover_stores_it(db_session, print_labels, lot):
    """Inventory 19 · case 09 (decision 80)."""
    portion = await _portion(db_session, lot, 5)
    portion.status = "label_pending"
    await db_session.flush()

    response = await print_labels(lot, portion.id)

    assert response.json()["data"]["labels"][0]["status"] == "stored"
    await db_session.refresh(portion)
    assert portion.status == "stored"


async def test_portion_of_another_lot(print_labels, db_session, molho, make_lot, lot):
    """Inventory 19 · case 11."""
    other = await make_lot(molho, code="OP-2026-090", quantity=1000)

    response = await print_labels(lot, (await _portion(db_session, other, 1)).id)

    assert (response.status_code, error(response)["code"]) == (404, "PORTION_NOT_FOUND")


async def test_lot_of_another_company(client, as_admin_b, print_labels, db_session, lot):
    """Inventory 19 · case 12."""
    read = await client.get(f"{URL}/{lot.id}/labels", headers=as_admin_b)
    printed = await print_labels(lot, (await _portion(db_session, lot, 1)).id, headers=as_admin_b)

    assert (read.status_code, printed.status_code, error(printed)["code"]) == (404, 404, "LOT_NOT_FOUND")


async def test_cook_prints(db_session, print_labels, lot, as_cook):
    """Inventory 19 · case 13, revised by Inventory 39: the cook only reads in the app (decision 159)."""
    response = await print_labels(lot, (await _portion(db_session, lot, 1)).id, headers=as_cook)

    assert (response.status_code, error(response)["code"]) == (403, "FORBIDDEN_ROLE")


async def test_printable_and_reason_on_read(db_session, client, as_admin, molho, make_lot, lot):
    """Inventory 19 · case 14."""
    used = await _portion(db_session, lot, 1)
    used.status = "used"
    replaced = await _portion(db_session, lot, 2)
    replaced.status = "replaced"
    old = await make_lot(molho, code="OP-2026-050", quantity=1000, expires_in=-1, produced_ago=80)
    await db_session.flush()

    labels = (await client.get(f"{URL}/{lot.id}/labels", headers=as_admin)).json()["data"]["labels"]
    expired = (await client.get(f"{URL}/{old.id}/labels", headers=as_admin)).json()["data"]["labels"]

    by_number = {label["portion_number"]: label for label in labels}
    assert (by_number[1]["printable"], by_number[1]["not_printable_reason"]) == (False, "Esta porção não está mais no estoque.")
    assert by_number[3]["printable"] is True and by_number[3]["not_printable_reason"] is None
    assert labels[-1]["portion_number"] == 2  # replaced ones last
    assert (expired[0]["printable"], expired[0]["not_printable_reason"]) == (False, "Lote vencido: não imprime etiqueta nova.")


async def test_unknown_lot(client, as_admin):
    """Inventory 19 · case 12 (unknown id)."""
    response = await client.post(f"{URL}/{uuid.uuid4()}/label-prints", json={"portion_ids": [str(uuid.uuid4())]}, headers=as_admin)

    assert response.status_code == 404
