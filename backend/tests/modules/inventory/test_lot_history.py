"""History and origin of a lot (Inventory 19 · cases 15 to 22; decision 72)."""

from decimal import Decimal

import pytest

from src.modules.auth.public import CompanyRole, SecurityContext
from src.modules.inventory.database.model import StockLot
from src.modules.inventory.services import lots

pytestmark = pytest.mark.anyio

URL = "/api/v1/inventory/lots"


@pytest.fixture
def ctx(admin_a, company_a) -> SecurityContext:
    return SecurityContext(user_id=admin_a[0].id, company_id=company_a.id, role=CompanyRole.ADMIN, name="Admin A")


@pytest.fixture
def legacy_use(add_movement, db_session, ctx):
    """A Saída of an order as the closing wrote it before Stock-Count 22 (production_use with the
    reference), with its lot parts: (lot or None, quantity in the base unit)."""

    async def factory(item, lot, parts: list[tuple[StockLot | None, int]]) -> None:
        total = sum(quantity for _, quantity in parts)
        line = await add_movement(
            item,
            movement_type="production_use",
            quantity=str(-total),
            input_unit=item.base_unit,
            origin="production",
            reference_id=lot.reference_id,
            reference_code=lot.code,
        )
        if item.kind != "semi_prepared":
            return  # a raw item has no lot parts
        loaded = [(await db_session.get(StockLot, source.id) if source else None, Decimal(-quantity)) for source, quantity in parts]
        await lots.write_parts(db_session, ctx, line, loaded)

    return factory


@pytest.fixture
async def scene(make_item, make_lot, add_unlotted, with_cost, legacy_use):
    """Caldo (semi) with 0.4 L without lot and OP-2026-070 (3 L). OP-2026-090 made Molho from
    Tomate (2 kg) and Caldo (1 L: 0.4 L without lot + 0.6 L of OP-070). Then OP-2026-091 used
    1 L of OP-070 (Consumo em OP). The Saídas are legacy lines (Stock-Count 22 D7)."""
    tomate = await make_item(name="Tomate")
    await with_cost(tomate, 10000, "0.008")
    caldo = await make_item(name="Caldo", kind="semi_prepared", base_unit="ml", unit="l")
    molho = await make_item(name="Molho", kind="semi_prepared", base_unit="ml", unit="l")
    await add_unlotted(caldo, 400)
    source = await make_lot(caldo, code="OP-2026-070", quantity=3000, expires_in=100)
    made = await make_lot(molho, code="OP-2026-090", quantity=3000)
    await legacy_use(tomate, made, [(None, 2000)])
    await legacy_use(caldo, made, [(None, 400), (source, 600)])
    arroz = await make_item(name="Arroz", kind="semi_prepared")
    await legacy_use(caldo, await make_lot(arroz, code="OP-2026-091", quantity=1000), [(source, 1000)])
    return {"tomate": tomate, "caldo": caldo, "molho": molho, "source": source, "made": made}


@pytest.fixture
def old_line(add_movement, db_session, ctx):
    """A manual line from before Inventory 29, on the lot of Caldo."""

    async def factory(scene, movement_type: str, quantity: int):
        line = await add_movement(
            scene["caldo"], movement_type=movement_type, quantity=str(-quantity), input_unit="ml", reason="Antes"
        )
        await lots.write_parts(db_session, ctx, line, [(await db_session.get(StockLot, scene["source"].id), Decimal(-quantity))])

    return factory


async def _history(client, headers, lot_id, **params) -> dict:
    return (await client.get(f"{URL}/{lot_id}/movements", params=params, headers=headers)).json()


async def test_history_newest_first_with_labels(client, as_admin, scene, old_line):
    """Inventory 19 · case 15."""
    await old_line(scene, "production_use", 500)
    await old_line(scene, "waste", 200)

    rows = (await _history(client, as_admin, scene["source"].id))["data"]

    assert [(row["label"], row["quantity"]) for row in rows] == [
        ("Perda", "-0.200"),
        ("Saída", "-0.500"),
        ("Consumo em OP", "-1.000"),
        ("Consumo em OP", "-0.600"),
        ("Entrada de produção", "3.000"),
    ]
    assert rows[2]["reference"]["code"] == "OP-2026-091"
    assert rows[0]["movement_code"].startswith("MV-")


async def test_running_balance_of_the_lot(client, as_admin, scene):
    """Inventory 19 · case 16."""
    rows = (await _history(client, as_admin, scene["source"].id))["data"]

    assert [row["lot_balance_after"] for row in rows] == ["1.400", "2.400", "3.000"]


async def test_consumo_em_op_only_for_lines_of_an_order(client, as_admin, scene, old_line):
    """Inventory 19 · case 17 (decision 72)."""
    await old_line(scene, "production_use", 100)

    rows = (await _history(client, as_admin, scene["source"].id))["data"]

    assert {(row["movement_type"], row["label"], row["reference"] is not None) for row in rows if row["movement_type"] == "production_use"} == {
        ("production_use", "Consumo em OP", True),
        ("production_use", "Saída", False),
    }


async def test_history_pagination(client, as_admin, scene):
    """Inventory 19 · case 18."""
    page = await _history(client, as_admin, scene["source"].id, page=2, page_size=2)

    assert page["meta"]["total_items"] == 3
    assert [row["label"] for row in page["data"]] == ["Entrada de produção"]


async def test_origin_raw_without_lots_and_semi_with_its_lots(client, as_admin, scene):
    """Inventory 19 · case 19."""
    data = (await client.get(f"{URL}/{scene['made'].id}/inputs", headers=as_admin)).json()["data"]

    by_name = {row["item"]["name"]: row for row in data}
    assert (by_name["Tomate"]["kind"], by_name["Tomate"]["quantity"], by_name["Tomate"]["lots"]) == ("raw", "2.000", [])
    assert by_name["Caldo"]["quantity"] == "1.000"
    assert [(entry["lot"] and entry["lot"]["code"], entry["quantity"]) for entry in by_name["Caldo"]["lots"]] == [
        (None, "0.400"),
        ("OP-2026-070", "0.600"),
    ]


async def test_origin_with_raw_items_only(client, as_admin, scene, make_item, make_lot, legacy_use):
    """Inventory 19 · case 20: a lot made only from raw items lists them without lots."""
    made = await make_lot(await make_item(name="Purê", kind="semi_prepared"), code="OP-2026-092", quantity=800)
    await legacy_use(scene["tomate"], made, [(None, 1000)])

    data = (await client.get(f"{URL}/{made.id}/inputs", headers=as_admin)).json()["data"]

    assert [(row["item"]["name"], row["kind"], row["quantity"], row["lots"]) for row in data] == [("Tomate", "raw", "1.000", [])]


async def test_history_and_origin_of_another_company(client, as_admin_b, scene):
    """Inventory 19 · case 21."""
    history = await client.get(f"{URL}/{scene['source'].id}/movements", headers=as_admin_b)
    inputs = await client.get(f"{URL}/{scene['made'].id}/inputs", headers=as_admin_b)

    assert (history.status_code, inputs.status_code) == (404, 404)


async def test_no_values_in_reais(client, as_admin, scene):
    """Inventory 19 · case 22."""
    money = ("total_value", "unit_cost", "average_cost", "cost")
    for path in ("movements", "inputs", "labels"):
        body = (await client.get(f"{URL}/{scene['made'].id}/{path}", headers=as_admin)).text
        assert not any(f'"{key}"' in body for key in money)
