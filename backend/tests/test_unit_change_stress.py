"""Stress of the change of unit (Inventory 63 §10, 17 to 25): real sessions and commits, requests through the
routes, every module writing about the item while it changes."""

import asyncio
import random
import time
import uuid
from collections import Counter
from decimal import Decimal

import pytest
from sqlalchemy import insert, select, text

from src.modules.auth.public import CompanyRole, SecurityContext
from src.modules.inventory.database.model import InventoryItem, StockMovement
from src.modules.inventory.schemas.unit_change import UnitChangeIn, UnitChangePreviewIn
from src.modules.inventory.services import unit_change
from src.modules.inventory.services.references import claim_item_references
from src.modules.inventory.services.replacement import get_item_lineage
from src.modules.inventory.valuation import stock_value
from src.modules.recipes.database.model import RecipeItem
from tests.item_replacement import recorded_statements
from tests.modules.inventory.conftest import (  # noqa: F401
    ADMIN_PASSWORD, add_movement, admin_a, admin_b, category_a, company_a, company_b, count_ctx, group_a, group_b, link_group_category, make_category, make_conservation_mode, make_item, make_item_group, with_cost,
)  # fmt: skip
from tests.modules.recipes.conftest import make_recipe, make_recipe_category  # noqa: F401
from tests.unit_change_world import (  # noqa: F401
    COUNTS, INVENTORY, LISTS, ORDERS, PURCHASES, RECIPES, REASON, Kitchen, kitchen, kitchen_of, real_factory,
)  # fmt: skip

pytestmark = pytest.mark.anyio

SEED = 20261223
CHANGES = 40
# Seconds after each confirmation is sent: before it takes the lock (it asks for a new preview), while it holds
# it (the write waits and is refused) and after it
WRITES_AFTER = ((0, 0.1), (0, 0.3), (0.1, 0.6))
UNITS = {"unit": "un", "new_quantity": "50"}
EXPECTED = {200, 201, 204, 409, 422}


def _code(response) -> str:
    return "ok" if response.status_code < 300 else response.json()["error"]["code"]


async def _change_until_it_holds(kitchen: Kitchen, item_id, attempts: int, seen: Counter, confirming: list[asyncio.Event] = ()):  # noqa: F811
    """What a person does in a busy kitchen: checks and confirms, again when something changed. The quantity
    typed is 5 un per kg of the stock shown."""
    for attempt in range(attempts):
        item = await kitchen.done("GET", f"{INVENTORY}/items/{item_id}")
        stock = Decimal(item["stock"])
        body = {"unit": "un"} | ({"new_quantity": str(stock * 5)} if stock > 0 else {"equivalent": {"quantity": "200", "unit": "g"}})
        checked = await kitchen.preview(item_id, **body)
        if checked.status_code != 200:
            assert _code(checked) == "UNIT_CHANGE_QUANTITY_MISMATCH", checked.text  # the stock moved in between
            seen[_code(checked)] += 1
            continue
        if attempt < len(confirming):
            confirming[attempt].set()
        answer = await kitchen.confirm(item_id, checked.json()["data"]["review_token"], **body)
        assert answer.status_code in EXPECTED, answer.text
        seen[_code(answer)] += 1
        if answer.status_code == 201:
            for each in confirming:
                each.set()
            return answer.json()["data"]["item"]
    return None


# --- the kitchen goes on working while the unit changes --------------------------------------------


async def _requests(kitchen: Kitchen, rng: random.Random, world: dict) -> list:  # noqa: F811
    """20 to 30 writes about the item, none knowing that its unit is changing."""
    item, tomato, supplier, base = world["item"], world["tomato"], world["supplier"], world["base"]
    send = kitchen.send
    placed, draft = world["placed"], world["draft"]
    receipt = {
        "supplier_id": supplier, "missed": [],
        "received": [{"purchase_item_id": placed["items"][0]["id"], "quantity": "2", "unit": "kg", "total_value": "110.00"}],
    }  # fmt: skip
    once = [
        lambda: send("PATCH", f"{RECIPES}/recipes/{world['dish']['id']}", {"items": [kitchen.recipe_line(item, "0.300")]}),
        lambda: send("PATCH", f"{PURCHASES}/{draft['id']}", {
            "expected_updated_at": draft["updated_at"], "items": kitchen.purchase_body(item, "3", supplier_id=supplier)["items"],
        }),
        lambda: send("POST", f"{PURCHASES}/{placed['id']}/deliveries", receipt),
        lambda: send("PATCH", f"{LISTS}/{world['list']['id']}", {
            "expected_updated_at": world["list"]["updated_at"], "item_ids": [tomato, item],
        }),
        lambda: send("PATCH", f"{COUNTS}/groups/{world['group']['id']}", {"item_ids": [item, tomato]}),
        lambda: send("POST", f"{ORDERS}/{world['order']['id']}/completion", {"actual_quantity": "2"}),
        lambda: send("POST", f"{COUNTS}/executions/{world['count']['id']}/start"),
    ]  # fmt: skip
    many = [
        lambda: send("POST", f"{RECIPES}/recipes", kitchen.recipe_body((item, "0.150"))),
        lambda: send("POST", PURCHASES, kitchen.purchase_body(item, supplier_id=supplier)),
        lambda: send("POST", LISTS, kitchen.list_body(item)),
        lambda: send("POST", f"{COUNTS}/groups", kitchen.group_body(item, tomato)),
        lambda: send("POST", ORDERS, {"lines": [{"recipe_id": base["id"], "quantity": "0.5"}]}),
        lambda: send("POST", f"{INVENTORY}/movements", kitchen.movement_body(item)),
        lambda: send("POST", f"{INVENTORY}/movements", kitchen.movement_body(item, "purchase", "1")),
        lambda: send("PATCH", f"{INVENTORY}/suppliers/{supplier}/items/{item}", {"price": f"{rng.randint(40, 60)}.00"}),
        lambda: send("POST", f"{INVENTORY}/items/{item}/cost-adjustment", {"unit_cost": "52.00", "reason": "Nota corrigida"}),
    ]
    calls = once + [rng.choice(many) for _ in range(rng.randint(20, 30) - len(once))]
    rng.shuffle(calls)
    return calls


async def _round(kitchen: Kitchen, shared: dict, number: int) -> dict:  # noqa: F811
    """An item of its own, open in every module."""
    item = await kitchen.item(f"Queijo {number}")
    supplier = await kitchen.supplier(item, f"Laticínios {number}")
    placed = await kitchen.done("POST", PURCHASES, kitchen.purchase_body(item, "2", supplier_id=supplier))
    placed = await kitchen.done("POST", f"{PURCHASES}/{placed['id']}/confirm", {"expected_updated_at": placed["updated_at"]})
    base = await kitchen.base_recipe((item, "1.000"))
    return shared | {
        "item": item, "supplier": supplier, "placed": placed, "base": base,
        "draft": await kitchen.done("POST", PURCHASES, kitchen.purchase_body(item, supplier_id=supplier)),
        "dish": await kitchen.recipe((item, "0.200")),
        "list": await kitchen.done("POST", LISTS, kitchen.list_body(item)),
        "group": await kitchen.done("POST", f"{COUNTS}/groups", kitchen.group_body(item)),
        "order": await kitchen.order(base),
        "count": await kitchen.count(item, start=False),
    }  # fmt: skip


async def test_the_unit_changes_while_every_module_writes(kitchen, capsys):  # noqa: F811
    """Case 17: 40 changes, each one against 20 to 30 requests at the same time."""
    rng = random.Random(SEED)
    await kitchen.base()
    shared = {"tomato": await kitchen.item("Tomate", "50", "400.00")}
    answers, tries = Counter(), Counter()
    sent = during = 0
    started = time.monotonic()
    for number in range(CHANGES):
        world = await _round(kitchen, shared, number)
        calls = await _requests(kitchen, rng, world)

        confirming = [asyncio.Event() for _ in WRITES_AFTER]

        async def later(call, delay, turn):
            """Half of the kitchen writes at any moment; the rest, around each of the first confirmations."""
            if turn < len(WRITES_AFTER):
                await confirming[turn].wait()
                delay = rng.uniform(*WRITES_AFTER[turn])
            await asyncio.sleep(delay)
            return await call()

        new, *responses = await asyncio.gather(
            _change_until_it_holds(kitchen, world["item"], 6, tries, confirming),
            *(later(call, rng.uniform(0, 0.25), index % 6) for index, call in enumerate(calls)),
        )
        sent += len(calls)
        during += new is not None
        for response in responses:
            assert response.status_code in EXPECTED, response.text
            answers[_code(response)] += 1
        if new is None:  # everything moved too fast; now that it is quiet, it goes through
            new = await _change_until_it_holds(kitchen, world["item"], 1, tries)
        assert new is not None
        assert await kitchen.still_pointing_to(world["item"]) == {}, number
        value = await kitchen.assert_the_books_close(world["item"], new["id"])
        lines = await kitchen.lines(world["item"], new["id"])
        moved = [line for line in lines if line.movement_type == "unit_change"]
        assert sum(line.total_value for line in moved) == 0
        assert value == sum(line.total_value for line in lines if line.movement_type != "unit_change")
        late = [line for line in lines if line.movement_type != "unit_change" and str(line.item_id) == new["id"]]
        assert late == []  # who asked for the old item never writes in the new one
        for each in await kitchen.done("GET", f"{LISTS}?page_size=100"):  # a company has up to 50
            await kitchen.done("DELETE", f"{LISTS}/{each['id']}")
    elapsed = time.monotonic() - started
    with capsys.disabled():
        print(f"\n{CHANGES} changes ({during} during the writes), {sent} requests, {elapsed:.0f} s; {dict(answers)}; {dict(tries)}")
    assert during >= CHANGES // 2  # otherwise the race was not exercised
    assert answers["ITEM_REPLACED"] > 0


async def test_twenty_equal_confirmations(kitchen):  # noqa: F811
    """Case 18."""
    item = await kitchen.item()
    token = (await kitchen.checked(item, **UNITS))["review_token"]
    responses = await asyncio.gather(*(kitchen.confirm(item, token, **UNITS) for _ in range(20)))
    assert Counter(response.status_code for response in responses) == {201: 20}
    assert len({response.json()["data"]["item"]["id"] for response in responses}) == 1
    assert len(await kitchen.links()) == 1


async def test_ten_different_confirmations(kitchen):  # noqa: F811
    """Case 19: in units and in liters."""
    item = await kitchen.item()
    bodies = [{"unit": "un" if n % 2 else "l", "new_quantity": str(10 + n)} for n in range(10)]
    tokens = [(await kitchen.checked(item, **body))["review_token"] for body in bodies]
    responses = await asyncio.gather(*(kitchen.confirm(item, token, **body) for token, body in zip(tokens, bodies, strict=True)))
    assert Counter(_code(response) for response in responses) == {"ok": 1, "ITEM_REPLACED": 9}
    [winner] = [response.json()["data"]["item"] for response in responses if response.status_code == 201]
    assert await kitchen.assert_the_books_close(item, winner["id"]) == 500


# --- against one other action on the same item -----------------------------------------------------


async def _reversal(kitchen, item):  # noqa: F811
    movement = await kitchen.done("POST", f"{INVENTORY}/movements", kitchen.movement_body(item, "purchase", "2"))
    return "POST", f"{INVENTORY}/movements/{movement['id']}/reversal", {"reason": REASON, "password": ADMIN_PASSWORD}


async def _placed(kitchen, item):  # noqa: F811
    draft = await kitchen.done("POST", PURCHASES, kitchen.purchase_body(item, "2"))
    placed = await kitchen.done("POST", f"{PURCHASES}/{draft['id']}/confirm", {"expected_updated_at": draft["updated_at"]})
    line = placed["items"][0]["id"]
    received = [{"purchase_item_id": line, "quantity": "2", "unit": "kg", "total_value": "110.00"}]
    return placed, line, {"supplier_id": None, "missed": [], "received": received}


async def _receipt(kitchen, item):  # noqa: F811
    placed, _, body = await _placed(kitchen, item)
    return "POST", f"{PURCHASES}/{placed['id']}/deliveries", body


async def _cancelled_receipt(kitchen, item):  # noqa: F811
    placed, line, body = await _placed(kitchen, item)
    await kitchen.done("POST", f"{PURCHASES}/{placed['id']}/deliveries", body)
    return "POST", f"{PURCHASES}/{placed['id']}/items/{line}/cancel-receipt", {"reason": REASON, "password": ADMIN_PASSWORD}


async def _validation(kitchen, item):  # noqa: F811
    execution = await kitchen.count(item)
    path = f"{COUNTS}/executions/{execution['id']}"
    [row] = await kitchen.done("GET", f"{path}/items")
    body = {"version": row["version"], "measurements": [{"quantity": "9", "unit": "kg"}]}
    await kitchen.done("PATCH", f"{path}/items/{row['id']}", body)
    await kitchen.done("POST", f"{path}/submit")
    return "POST", f"{path}/validate", {"purchases_attested": True}


@pytest.mark.parametrize("action", [_reversal, _receipt, _cancelled_receipt, _validation])
async def test_the_change_against_another_action(kitchen, action):  # noqa: F811
    """Case 20: 20 rounds. One of them is refused, or both hold, one after the other."""
    rng = random.Random(SEED)
    seen = Counter()
    for number in range(20):
        item = await kitchen.item(f"Queijo {number}")
        method, path, body = await action(kitchen, item)
        stock = Decimal((await kitchen.done("GET", f"{INVENTORY}/items/{item}"))["stock"])
        typed = {"unit": "un", "new_quantity": str(stock * 5)}
        checked = await kitchen.checked(item, **typed)
        # A blocked preview has no token: an open count that measured the item. The answer must agree
        token = checked["review_token"] or "0" * 64

        async def other(delay=rng.uniform(0, 0.12)):
            await asyncio.sleep(delay)  # the password of the change takes about as long
            return await kitchen.send(method, path, body)

        change, response = await asyncio.gather(kitchen.confirm(item, token, **typed), other())
        assert {change.status_code, response.status_code} <= EXPECTED, (change.text, response.text)
        assert "ok" in (_code(change), _code(response)), (change.text, response.text)
        seen[_code(change), _code(response)] += 1
        items = [item] + ([change.json()["data"]["item"]["id"]] if change.status_code == 201 else [])
        await kitchen.assert_the_books_close(*items)
        if change.status_code == 201:
            assert await kitchen.still_pointing_to(item) == {}
    assert sum(seen.values()) == 20, seen


# --- several changes at once -----------------------------------------------------------------------


async def test_two_items_of_the_same_recipe(kitchen):  # noqa: F811
    """Case 21: 10 rounds; both hold, or one asks for a new preview."""
    await kitchen.base()
    for number in range(10):
        pair = [await kitchen.item(f"Queijo {number}"), await kitchen.item(f"Presunto {number}")]
        recipe = await kitchen.recipe((pair[0], "0.200"), (pair[1], "0.100"))
        tokens = [(await kitchen.checked(item, **UNITS))["review_token"] for item in pair]
        responses = await asyncio.gather(*(kitchen.confirm(i, t, **UNITS) for i, t in zip(pair, tokens, strict=True)))
        found = [_code(response) for response in responses]
        assert sorted(found) in (["UNIT_CHANGE_REVIEW_STALE", "ok"], ["ok", "ok"])
        new = {response.json()["data"]["item"]["id"] for response in responses if response.status_code == 201}
        for item, code in zip(pair, found, strict=True):
            if code != "ok":
                token = (await kitchen.checked(item, **UNITS))["review_token"]
                new.add((await kitchen.confirm(item, token, **UNITS)).json()["data"]["item"]["id"])
        stored = await kitchen.done("GET", f"{RECIPES}/recipes/{recipe['id']}")
        assert {line["inventory_item"]["id"] for line in stored["items"]} == new
        assert {line["gross_quantity"] for line in stored["items"]} == {"1.000", "0.500"}


async def test_two_companies_never_wait_for_each_other(kitchen):  # noqa: F811
    """Case 22: while one company is held by a change, the other one changes a unit and keeps writing."""
    async with kitchen_of(kitchen.factory, "Vizinha") as neighbour:
        ours, theirs = await kitchen.item(), await neighbour.item()
        ctx = SecurityContext(user_id=uuid.uuid4(), company_id=kitchen.company_id, role=CompanyRole.ADMIN, name="Admin R")
        async with kitchen.factory() as holding:
            await claim_item_references(holding, ctx)
            async with asyncio.timeout(4):  # under the 5 s a change waits for its own company
                token = (await neighbour.checked(theirs, **UNITS))["review_token"]
                writes = [neighbour.send("POST", LISTS, neighbour.list_body(theirs)) for _ in range(5)]
                results = await asyncio.gather(neighbour.confirm(theirs, token, **UNITS), *writes)
            assert {response.status_code for response in results} <= EXPECTED
            await holding.rollback()
        sides = []
        for side, item in ((kitchen, ours), (neighbour, theirs)):
            movements = [side.send("POST", f"{INVENTORY}/movements", side.movement_body(item)) for _ in range(10)]
            sides += [_change_until_it_holds(side, item, 5, Counter()) if side is kitchen else asyncio.sleep(0), *movements]
        for response in await asyncio.gather(*sides):
            if hasattr(response, "status_code"):
                assert response.status_code in EXPECTED, response.text
        for side, item in ((kitchen, ours), (neighbour, theirs)):
            links = await side.links()
            assert {link.company_id for link in links} <= {side.company_id}
            await side.assert_the_books_close(item, *(link.new_item_id for link in links))


# --- volume ----------------------------------------------------------------------------------------

_CLONE = """
INSERT INTO {table}
SELECT (jsonb_populate_record(NULL::{table}, to_jsonb(source) || jsonb_build_object({fields}))).*
FROM {table} source, generate_series(1, :times) g WHERE source.{key} = :id
"""


async def _clone(session, table: str, source_id, times: int, *, key: str = "id", **fields) -> None:
    """Copies of a row written by the routes, with ids that the copies of its children can compute."""
    listed = ", ".join(f"'{name}', {value}" for name, value in fields.items())
    query = _CLONE.format(table=table, key=key, fields=listed)
    await session.execute(text(query), {"times": times, "id": str(source_id)})


def _copy_of(column: str) -> str:
    return f"md5(source.{column}::text || '-' || g)::uuid"


async def _volume(kitchen: Kitchen, item, *, recipes: int, purchases: int, lists: int, groups: int, movements: int) -> None:  # noqa: F811
    dish = await kitchen.recipe((item, "0.200"))
    purchase = await kitchen.done("POST", PURCHASES, kitchen.purchase_body(item))
    purchase_list = await kitchen.done("POST", LISTS, kitchen.list_body(item))
    group = await kitchen.done("POST", f"{COUNTS}/groups", kitchen.group_body(item))
    named = {"name": "source.name || ' ' || g", "normalized_name": "source.normalized_name || ' ' || g"}
    async with kitchen.factory() as session:
        for table, source, child, parent, times, extra in (
            ("recipes", dish, "recipe_items", "recipe_id", recipes, named | {"code_number": "source.code_number + g"}),
            ("purchases", purchase, "purchase_items", "purchase_id", purchases, {"code_number": "source.code_number + g"}),
            ("purchase_lists", purchase_list, "purchase_list_items", "list_id", lists, named),
            ("stock_count_groups", group, "stock_count_group_items", "group_id", groups, named),
        ):
            await _clone(session, table, source["id"], times - 1, id=_copy_of("id"), **extra)
            own_id = {"id": _copy_of("id")}
            await _clone(session, child, source["id"], times - 1, key=parent, **own_id, **{parent: _copy_of(parent)})
        stored = await session.get(InventoryItem, uuid.UUID(item))
        rows = [
            {
                "company_id": stored.company_id, "created_by": stored.created_by, "item_id": stored.id,
                "movement_type": "purchase" if n % 2 else "production_use", "input_quantity": Decimal(10 if n % 2 else -10),
                "input_unit": "g", "applied_factor": Decimal(1), "quantity": Decimal(10 if n % 2 else -10),
                "total_value": Decimal("0.50" if n % 2 else "-0.50"), "unit_cost": Decimal("0.05"),
                "average_cost_after": Decimal("0.05"), "balance_after": Decimal(10000 if n % 2 else 9990), "actor_name": "Admin R",
            }
            for n in range(movements)
        ]  # fmt: skip
        await session.execute(insert(StockMovement), rows)
        await session.commit()


async def test_an_item_with_a_long_history(kitchen, capsys):  # noqa: F811
    """Case 23: a preview and a confirmation under 5 s each, with as many queries as for a small item."""
    await kitchen.base()
    small, large = await kitchen.item("Pouco usado"), await kitchen.item("Muito usado")
    await _volume(kitchen, small, recipes=3, purchases=3, lists=3, groups=3, movements=10)
    async with kitchen.factory() as session:  # the code numbers of the copies are taken
        for table in ("recipe_code_counters", "purchase_counters"):
            await session.execute(text(f"UPDATE {table} SET last_number = last_number + 100 WHERE company_id = :id"), {"id": kitchen.company_id})
        await session.commit()
    await _volume(kitchen, large, recipes=1000, purchases=200, lists=100, groups=50, movements=5000)
    figures = {}
    for item in (small, large):
        with recorded_statements() as reading:
            started = time.monotonic()
            checked = await kitchen.checked(item, **UNITS)
            previewed = time.monotonic() - started
        with recorded_statements() as writing:
            started = time.monotonic()
            response = await kitchen.confirm(item, checked["review_token"], **UNITS)
            confirmed = time.monotonic() - started
        assert response.status_code == 201, response.text
        assert await kitchen.still_pointing_to(item) == {}
        figures[item] = (previewed, confirmed, len(reading), len(writing), len(checked["recipes"]))
    with capsys.disabled():
        print(f"\npreview {figures[large][0]:.2f} s, confirmation {figures[large][1]:.2f} s, statements {figures}")
    assert (figures[small][4], figures[large][4]) == (3, 1000)
    assert figures[large][0] < 5 and figures[large][1] < 5
    assert figures[large][2] <= figures[small][2] + 5
    assert figures[large][3] <= figures[small][3] + 20


# --- chains and random books -----------------------------------------------------------------------


async def _closing(kitchen: Kitchen) -> dict:  # noqa: F811
    """Every item measured at its book."""
    execution = await kitchen.done("POST", f"{COUNTS}/executions", {"scope": "all", "start": True})
    path = f"{COUNTS}/executions/{execution['id']}"
    for row in await kitchen.done("GET", f"{path}/items?page_size=100"):
        unit = row["item"]["unit"]
        stock = (await kitchen.done("GET", f"{INVENTORY}/items/{row['item']['id']}"))["stock"]
        body = {"version": row["version"], "measurements": [{"quantity": stock, "unit": unit}]}
        await kitchen.done("PATCH", f"{path}/items/{row['id']}", body)
    await kitchen.done("POST", f"{path}/submit")
    return await kitchen.done("POST", f"{path}/validate", {"purchases_attested": True})


async def test_a_chain_back_to_the_first_unit(kitchen):  # noqa: F811
    """Case 24: kg, un, L and kg again, with movements in each unit, inside one cycle of the CMV."""
    item = await kitchen.item()
    await _closing(kitchen)
    chain, unit = [item], "kg"
    for new_unit, new_quantity in (("un", "37"), ("l", "8.123"), ("kg", "9.5"), (None, None)):
        await kitchen.done("POST", f"{INVENTORY}/movements", kitchen.movement_body(chain[-1], "purchase", "1", unit))
        await kitchen.done("POST", f"{INVENTORY}/movements", kitchen.movement_body(chain[-1], "waste", "0.5", unit))
        if new_unit is None:
            break
        typed = {"unit": new_unit, "new_quantity": new_quantity}
        checked = await kitchen.checked(chain[-1], **typed)
        response = await kitchen.confirm(chain[-1], checked["review_token"], **typed)
        assert response.status_code == 201, response.text
        chain, unit = [*chain, response.json()["data"]["item"]["id"]], new_unit
    lines = await kitchen.lines(*chain)
    value = await kitchen.assert_the_books_close(*chain)
    assert value == sum(line.total_value for line in lines if line.movement_type != "unit_change")
    assert len(await kitchen.links()) == 3
    async with kitchen.factory() as session:
        ctx = SecurityContext(user_id=uuid.uuid4(), company_id=kitchen.company_id, role=CompanyRole.ADMIN, name="Admin R")
        lineage = await get_item_lineage(session, ctx)
    assert {lineage.newest(uuid.UUID(each)) for each in chain} == {uuid.UUID(chain[-1])}

    closing = await _closing(kitchen)

    cycle = await kitchen.done("GET", f"{COUNTS}/cmv/cycles/{closing['id']}")
    bought = sum(line.total_value for line in lines if line.movement_type == "purchase")
    lost = -sum(line.total_value for line in lines if line.movement_type == "waste")
    assert (Decimal(cycle["opening_value"]), Decimal(cycle["entries_value"])) == (500, bought)
    assert abs(Decimal(cycle["closing_value"]) - value) <= Decimal("0.05")
    assert abs(Decimal(cycle["total"]) - lost) <= Decimal("0.05")
    [row] = cycle["items"]
    assert (row["item_id"], row["unit"]) == (chain[-1], "kg")


async def test_random_books_keep_their_value(
    db_session, count_ctx, make_item, with_cost, make_recipe, monkeypatch, capsys  # noqa: F811
):
    """Case 25: 300 items; what the preview showed is what the ledger and the recipes hold."""
    rng = random.Random(SEED)

    async def right_password(*args, **kwargs):
        return True

    monkeypatch.setattr(unit_change, "verify_user_password", right_password)
    checked_recipes = skipped = 0
    for number in range(300):
        db_session.expunge_all()  # a flush looks at every object of the session
        old_base = rng.choice(["g", "ml", "un"])
        new_unit = rng.choice([unit for unit in ("kg", "g", "l", "ml", "un") if unit_change.base_unit_of(unit) != old_base])
        item = await make_item(
            name=f"Insumo {number}", base_unit=old_base, unit=old_base, min_stock=Decimal(rng.randint(0, 50)), max_stock=Decimal(9000)
        )
        balance = Decimal(rng.randint(1, 200_000)) if old_base != "un" else Decimal(rng.randint(1, 500_000)) / 1000
        await with_cost(item, str(balance), str(Decimal(rng.randint(1, 5_000_000)) / 10**6))
        average = (await unit_change.describe_item(db_session, item)).average_cost
        recipe = await make_recipe(f"Prato {number}", lines=[(item, rng.randint(1, 2000))])
        typed = Decimal(rng.randint(1, 90_000)) if new_unit in ("g", "ml") else Decimal(rng.randint(1, 900_000)) / 1000
        body = {"unit": new_unit, "new_quantity": str(typed)}
        shown = await unit_change.preview_unit_change(db_session, count_ctx, item.id, UnitChangePreviewIn.model_validate(body))
        [row] = shown.recipes
        choice = [{"recipe_id": str(recipe.id), "quantity": "1"}] if row.is_zero else []
        payload = UnitChangeIn.model_validate(
            body | {"review_token": shown.review_token, "password": "x", "recipes": choice}
        )
        done = await unit_change.change_unit(db_session, count_ctx, item.id, payload)

        value = stock_value(balance, average)
        entry = await db_session.scalar(select(StockMovement).where(StockMovement.item_id == done.item.id))
        assert entry.total_value == value
        assert done.item.stock_value == shown.new_item.stock_value == shown.item.stock_value == value, number
        assert (done.item.stock, done.item.average_cost) == (shown.new_item.stock, shown.new_item.average_cost)
        assert (done.item.min_stock, done.item.max_stock) == (shown.new_item.min_stock, shown.new_item.max_stock)
        line = await db_session.scalar(select(RecipeItem).where(RecipeItem.recipe_id == recipe.id))
        assert line.inventory_item_id == done.item.id
        if row.is_zero:
            skipped += 1
            assert line.gross_base == 1
            continue
        assert line.gross_base == row.new_quantity
        # The cost of the recipe moves by the deviation the person saw
        cost = line.gross_base * entry.average_cost_after
        promised = row.old_quantity * average * (1 + row.deviation_percent / 100)
        assert abs(cost - promised) <= abs(promised) * Decimal("0.001") + Decimal("0.01"), number
        checked_recipes += 1
    with capsys.disabled():
        print(f"\n300 books: {checked_recipes} recipes at the cost shown, {skipped} corrected by hand")
