"""The correction of items by a reviewed spreadsheet (scripts/sheet_correction.py), on synthetic data."""

import csv
import uuid
from decimal import Decimal

import pytest
from sqlalchemy import func, select

from scripts import sheet_correction as sc
from src.modules.inventory.database.model import (
    InventoryItem,
    InventoryItemReplacement,
    StockMovement,
)
from src.modules.inventory.normalization import normalize_name
from src.modules.recipes.database.model import Recipe, RecipeItem
from tests.modules.recipes.conftest import (  # noqa: F401
    make_recipe,
    make_recipe_category,
)
from tests.modules.stock_count.conftest import start_count, unit
from tests.modules.stock_count.write_off_helpers import measured

pytestmark = pytest.mark.anyio

REASON = "Correção por planilha 29/12/2026"
ITEM_HEADER = list(sc.ITEM_COLUMNS)
RECIPE_HEADER = list(sc.RECIPE_COLUMNS)


def _write(path, header, rows) -> None:
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(header)
        for row in rows:
            writer.writerow([row.get(column, "") for column in header])


def item_row(sku, name, unit_, **fields) -> dict:
    return {"sku": sku, "nome_atual": name, "unidade_atual": unit_, "unidade_nova": unit_} | fields


@pytest.fixture
def plan_files(tmp_path):
    def build(items, recipes=()):
        items_path, recipes_path = tmp_path / "plano-insumos.csv", tmp_path / "plano-fichas.csv"
        _write(items_path, ITEM_HEADER, items)
        _write(recipes_path, RECIPE_HEADER, recipes)
        return sc.read_item_plan(items_path), sc.read_recipe_plan(recipes_path)

    return build


@pytest.fixture
def add_line(db_session):
    """A recipe line typed in `unit_`, FC 1."""

    async def add(recipe, item, quantity: str, unit_: str, base: str) -> RecipeItem:
        line = RecipeItem(
            company_id=recipe.company_id, recipe_id=recipe.id, inventory_item_id=item.id, position=0,
            input_unit=unit_, gross_quantity=Decimal(quantity), net_quantity=Decimal(quantity),
            correction_factor=Decimal(1), gross_base=Decimal(base),
        )  # fmt: skip
        db_session.add(line)
        await db_session.flush()
        return line

    return add


@pytest.fixture
async def world(db_session, make_item, with_cost, make_package, make_recipe, add_line) -> dict:  # noqa: F811
    """One company with every kind of correction of the plan, committed (the script rolls back between
    phases)."""
    items = {
        "flour": await make_item(name="Farinha", sku="S-1"),  # g shown in kg
        "milk": await make_item(name="Leite", sku="S-2", base_unit="ml", unit="l"),
        "bread": await make_item(name="Pão", sku="S-3", base_unit="un", unit="un", min_stock=None, max_stock=None),
        "egg": await make_item(name="Ovo", sku="S-4", base_unit="un", unit="un", min_stock=None, max_stock=None),
        "old_cheese": await make_item(name="Queijo", sku="S-5"),
        "new_cheese": await make_item(name="Queijo novo", sku="S-6"),
        "onion": await make_item(name="Cebola", sku="S-7"),
        "white_onion": await make_item(name="Cebola branca", sku="S-8"),
        "jam": await make_item(name="Geleia", sku="S-9", base_unit="un", unit="un", is_active=False, min_stock=None, max_stock=None),
        "pepper": await make_item(name="Pimenta", sku="S-10", base_unit="un", unit="un", min_stock=None, max_stock=None),
        "salt": await make_item(name="Sal", sku="S-11"),
    }  # fmt: skip
    await with_cost(items["flour"], 10000, "0.005")
    await with_cost(items["milk"], 5000, "0.004")
    await with_cost(items["bread"], 10, "0.5")
    await with_cost(items["pepper"], 2, "4")
    await with_cost(items["salt"], 1000, "0.002")
    await make_package(items["bread"], name="Saco", factor="10")
    recipes = {
        "meatball": await make_recipe("Polpeta"),
        "sauce": await make_recipe("Molho Sugo"),
        "toast": await make_recipe("Torrada"),
    }
    await add_line(recipes["meatball"], items["bread"], "2", "un", "2")
    await add_line(recipes["sauce"], items["onion"], "0.7", "kg", "700")
    await add_line(recipes["toast"], items["jam"], "1", "un", "1")
    await db_session.commit()
    # Ids only: the script rolls back between phases, which expires these objects
    return {"items": {key: item.id for key, item in items.items()}, "recipes": {key: recipe.id for key, recipe in recipes.items()}}


PLAN = [
    item_row("S-1", "Farinha", "kg", nome_novo="Farinha de trigo", saldo_base_atual="10000", custo_base_atual="0.005",
             saldo_base_novo="10007", preco_novo="6.3333", preco_por="kg"),
    item_row("S-2", "Leite", "l", unidade_nova="ml", saldo_base_atual="5000", custo_base_atual="0.004", saldo_base_novo="4000"),
    item_row("S-3", "Pão", "un", unidade_nova="g", fator_troca="50", saldo_base_atual="10", custo_base_atual="0.5",
             saldo_base_novo="500"),
    item_row("S-4", "Ovo", "un", unidade_nova="g", fator_troca="60", saldo_base_novo="0", preco_novo="20", preco_por="kg"),
    item_row("S-6", "Queijo novo", "kg", nome_novo="Queijo"),  # before the row that frees the name
    item_row("S-5", "Queijo", "kg", nome_novo="Queijo velho"),
    item_row("S-8", "Cebola branca", "kg", nome_novo="Cebola"),
    item_row("S-7", "Cebola", "kg", nome_novo="Cebola (duplicado)", inativar="sim"),
    item_row("S-10", "Pimenta", "un", unidade_nova="g", fator_troca="400", saldo_base_atual="2", custo_base_atual="4",
             saldo_base_novo="800"),
    item_row("S-11", "Sal", "kg", nome_novo="Sal refinado", saldo_base_atual="1000", custo_base_atual="0.002", preco_novo="0",
             preco_por="kg"),
]  # fmt: skip
RECIPES = [
    {"ficha": "Molho Sugo", "sku_atual": "S-7", "quantidade_atual": "0.7", "unidade_atual": "kg",
     "sku_novo": "S-8", "quantidade_nova": "0.7", "unidade_nova": "kg"},
    {"ficha": "Torrada", "sku_atual": "S-9", "quantidade_atual": "1", "unidade_atual": "un",
     "sku_novo": "S-10", "quantidade_nova": "400", "unidade_nova": "g"},
]  # fmt: skip


@pytest.fixture
async def ctx(db_session, company_a, admin_a):
    return await sc.actor_of(db_session, company_a.id)


@pytest.fixture
def cid(company_a) -> uuid.UUID:
    return company_a.id


async def _by_sku(session, company_id, sku) -> InventoryItem:
    stmt = select(InventoryItem).where(InventoryItem.company_id == company_id, InventoryItem.sku == sku)
    return await session.scalar(stmt.execution_options(populate_existing=True))


async def _ledger(session, item) -> list[StockMovement]:
    stmt = select(StockMovement).where(StockMovement.item_id == item.id).order_by(StockMovement.entry_number)
    return list(await session.scalars(stmt.execution_options(populate_existing=True)))


async def _count_lines(session) -> int:
    return await session.scalar(select(func.count()).select_from(StockMovement))


async def _recipe_lines(session, recipe_id) -> list[tuple[uuid.UUID, str, Decimal]]:
    stmt = select(RecipeItem).where(RecipeItem.recipe_id == recipe_id).execution_options(populate_existing=True)
    return [(line.inventory_item_id, line.input_unit, line.gross_quantity) for line in await session.scalars(stmt)]


async def _apply(session, ctx, plans):
    return await sc.apply_plan(session, ctx, *plans, reason=REASON)


async def test_the_report_writes_nothing(db_session, ctx, cid, world, plan_files):
    plans = plan_files(PLAN, RECIPES)
    lines = await _count_lines(db_session)
    review = await sc.review_plan(db_session, ctx, *plans, previews=True)
    printed: list[str] = []
    sc.print_report(review, out=printed.append)
    await db_session.rollback()
    report = "\n".join(printed)
    assert "nomes                                  6               6" in report
    assert "saldos                                 2               2" in report  # the replacements reach theirs
    assert "trocas de grandeza                     3               3" in report
    assert "trocas simples                         1               1" in report
    assert "ficha P-" not in report  # code then name
    assert "Polpeta: 2 un → 100 g" in report
    assert "fardos que não acompanham a troca: Saco" in report
    assert "depende da troca de unidade do SKU S-10" in report
    assert "SKU S-11: preço zero ignorado: o custo não muda" in report
    assert await _count_lines(db_session) == lines
    assert (await _by_sku(db_session, cid, "S-1")).name == "Farinha"
    order = [entry.plan.sku for entry in review.names]
    assert sorted(order) == ["S-1", "S-11", "S-5", "S-6", "S-7", "S-8"]
    assert order.index("S-5") < order.index("S-6") and order.index("S-7") < order.index("S-8")  # the CSV has them the other way
    assert {entry.plan.sku: entry.waits_for for entry in review.names if entry.waits_for} == {"S-6": ["S-5"], "S-8": ["S-7"]}


async def test_the_whole_plan_is_applied(db_session, ctx, cid, world, plan_files):
    log = await _apply(db_session, ctx, plan_files(PLAN, RECIPES))
    assert log.failed == {}
    items = {sku: await _by_sku(db_session, cid, sku) for sku in [f"S-{n}" for n in range(1, 12)] if sku != "S-9"}

    flour = await _ledger(db_session, items["S-1"])
    assert items["S-1"].name == "Farinha de trigo"
    assert (flour[-1].balance_after, flour[-1].average_cost_after) == (10007, Decimal("0.0063333"))
    assert [line.movement_type for line in flour] == ["initial_balance", "cost_adjustment", "stock_adjustment", "cost_adjustment"]
    assert {line.reason for line in flour[1:]} == {REASON} and {line.actor_name for line in flour[1:]} == {"Sistema"}

    milk = await _ledger(db_session, items["S-2"])
    assert (items["S-2"].unit, milk[-1].balance_after, milk[-1].average_cost_after) == ("ml", 4000, Decimal("0.004"))

    bread = await _ledger(db_session, items["S-3"])
    assert (items["S-3"].unit, items["S-3"].base_unit, items["S-3"].name) == ("g", "g", "Pão")
    assert (bread[-1].balance_after, bread[-1].average_cost_after, len(bread)) == (500, Decimal("0.01"), 1)

    egg = await _ledger(db_session, items["S-4"])
    assert (items["S-4"].unit, egg[-1].balance_after, egg[-1].average_cost_after) == ("g", 0, Decimal("0.02"))

    assert (items["S-5"].name, items["S-6"].name) == ("Queijo velho", "Queijo")
    assert (items["S-7"].name, items["S-7"].is_active, items["S-8"].name) == ("Cebola (duplicado)", False, "Cebola")
    pepper = await _ledger(db_session, items["S-10"])
    assert (items["S-10"].unit, pepper[-1].balance_after, pepper[-1].average_cost_after) == ("g", 800, Decimal("0.01"))
    assert items["S-11"].name == "Sal refinado"
    assert len(await _ledger(db_session, items["S-11"])) == 1  # price zero: no cost written

    recipes = world["recipes"]
    assert await _recipe_lines(db_session, recipes["meatball"]) == [(items["S-3"].id, "g", 100)]
    assert await _recipe_lines(db_session, recipes["sauce"]) == [(items["S-8"].id, "kg", Decimal("0.7"))]
    assert await _recipe_lines(db_session, recipes["toast"]) == [(items["S-10"].id, "g", 400)]


async def test_a_replacement_with_and_without_balance(db_session, ctx, cid, world, plan_files):
    await _apply(db_session, ctx, plan_files(PLAN, RECIPES))
    links = {
        row.new_quantity: row
        for row in await db_session.scalars(select(InventoryItemReplacement).where(InventoryItemReplacement.company_id == cid))
    }
    assert sorted(links) == [50, 60, 400]
    assert (links[50].from_balance, links[60].from_balance) == (True, False)
    assert {row.review_token for row in links.values()} == {f"planilha-{row.old_item_id.hex}" for row in links.values()}
    old = await db_session.get(InventoryItem, links[50].old_item_id, populate_existing=True)
    assert (old.sku, old.is_active, old.name) == (None, False, "Pão (antigo, un, " + old.name.split(", ")[-1])


async def test_a_second_run_changes_nothing(db_session, ctx, world, plan_files):
    plans = plan_files(PLAN, RECIPES)
    await _apply(db_session, ctx, plans)
    lines = await _count_lines(db_session)
    log = await _apply(db_session, ctx, plans)
    assert (dict(log.done), log.failed, await _count_lines(db_session)) == ({}, {}, lines)
    review = await sc.review_plan(db_session, ctx, *plans)
    assert [(entry.plan.sku, entry.steps, entry.skip) for entry in review.items if entry.steps or entry.skip] == []
    assert [recipe.plan.recipe_name for recipe in review.recipes if recipe.pending or recipe.skip] == []


@pytest.mark.parametrize("stop_at", ["_restore_cost", "_price", "_move_recipe_line", "_deactivate"])
async def test_a_run_stopped_halfway_is_resumed(db_session, ctx, cid, world, plan_files, monkeypatch, stop_at):
    """The services commit one by one: a run may stop between two steps of the same item (the increase of
    the balance and the average set back; the replacement and the price)."""
    plans = plan_files(PLAN, RECIPES)
    real = getattr(sc, stop_at)

    async def stop(*args, **kwargs):
        raise KeyboardInterrupt

    monkeypatch.setattr(sc, stop_at, stop)
    if stop_at in ("_price", "_deactivate"):
        monkeypatch.setitem(sc._ITEM_WRITERS, sc.Step.PRICE if stop_at == "_price" else sc.Step.DEACTIVATE, stop)
    with pytest.raises(KeyboardInterrupt):
        await _apply(db_session, ctx, plans)
    monkeypatch.setattr(sc, stop_at, real)
    monkeypatch.setitem(sc._ITEM_WRITERS, sc.Step.PRICE, sc._price)
    monkeypatch.setitem(sc._ITEM_WRITERS, sc.Step.DEACTIVATE, sc._deactivate)
    await db_session.rollback()

    halfway = await sc.review_plan(db_session, ctx, *plans)
    assert [entry.plan.sku for entry in halfway.items if entry.skip] == []
    if stop_at == "_restore_cost":
        [flour] = [entry for entry in halfway.items if entry.plan.sku == "S-1"]
        assert flour.steps == [sc.Step.REPRICE]
    log = await _apply(db_session, ctx, plans)
    assert log.failed == {}
    review = await sc.review_plan(db_session, ctx, *plans)
    assert [entry.plan.sku for entry in review.items if entry.steps or entry.skip] == []
    flour = await _ledger(db_session, await _by_sku(db_session, cid, "S-1"))
    assert (flour[-1].balance_after, flour[-1].average_cost_after) == (10007, Decimal("0.0063333"))
    assert len(flour) == 4  # nothing written twice


async def test_an_item_that_changed_is_skipped_whole(db_session, ctx, cid, world, plan_files, add_movement):
    flour = await db_session.get(InventoryItem, world["items"]["flour"])
    await add_movement(flour, quantity="-500", movement_type="production_use", total_value=Decimal("-2.50"),
                       unit_cost=Decimal("0.005"), average_cost_after=Decimal("0.005"))  # fmt: skip
    await db_session.commit()
    plans = plan_files(PLAN, RECIPES)
    review = await sc.review_plan(db_session, ctx, *plans)
    [entry] = [entry for entry in review.items if entry.plan.sku == "S-1"]
    assert entry.skip == "o saldo é 9500 g; o plano espera 10000 ou 10007"
    lines = len(await _ledger(db_session, stored := await _by_sku(db_session, cid, "S-1")))
    await _apply(db_session, ctx, plans)
    stored = await _by_sku(db_session, cid, "S-1")
    assert (stored.name, len(await _ledger(db_session, stored))) == ("Farinha", lines)


async def test_the_onion_moves_before_the_duplicate_is_renamed(db_session, ctx, cid, world, plan_files):
    """The recipe leaves the duplicate first; if it cannot, the duplicate keeps its name and status."""
    line = await db_session.scalar(select(RecipeItem).where(RecipeItem.recipe_id == world["recipes"]["sauce"]))
    line.gross_quantity = line.net_quantity = Decimal("0.5")
    await db_session.commit()
    review = await sc.review_plan(db_session, ctx, *plan_files(PLAN, RECIPES))
    skipped = {entry.plan.sku: entry.skip for entry in review.items if entry.skip}
    assert skipped == {
        "S-7": "aguarda a ficha Molho Sugo, que foi pulada",
        "S-8": 'o nome "Cebola" já é do insumo "Cebola" (SKU S-7)',
    }
    assert review.recipes[0].skip.startswith("a linha do SKU S-7 tem 0.5 kg")


async def test_another_company_is_never_touched(db_session, ctx, cid, company_b, world, plan_files, make_item, with_cost):
    other = await make_item(company_b, name="Farinha", sku="S-1")
    await with_cost(other, 10000, "0.005")
    await make_item(company_b, name="Fermento", sku="S-99")
    company_b_id = company_b.id
    await db_session.commit()
    await _apply(db_session, ctx, plan_files(PLAN, RECIPES))
    stored = await _by_sku(db_session, company_b_id, "S-1")
    assert (stored.name, len(await _ledger(db_session, stored))) == ("Farinha", 1)
    with pytest.raises(sc.PlanError) as refused:
        await sc.review_plan(db_session, ctx, *plan_files([item_row("S-99", "Fermento", "kg", nome_novo="Fermento seco")]))
    assert refused.value.messages == ["SKU s-99: é de outra empresa."]
    with pytest.raises(sc.PlanError) as missing:
        await sc.review_plan(db_session, ctx, *plan_files([item_row("S-404", "Nada", "kg", nome_novo="Nada mais")]))
    assert missing.value.messages == ["SKU s-404: não existe nesta empresa."]


async def test_an_open_count_holds_the_replacement(client, db_session, ctx, as_admin, cid, world, plan_files):
    bread = await db_session.get(InventoryItem, world["items"]["bread"])
    execution, [row] = await start_count(client, as_admin, [bread])
    await measured(client, as_admin, execution, row, unit("9", "un"))
    plans = plan_files([item_row("S-3", "Pão", "un", nome_novo="Pão francês", unidade_nova="g", fator_troca="50",
                                 saldo_base_atual="10", custo_base_atual="0.5", saldo_base_novo="500")])  # fmt: skip
    log = await _apply(db_session, ctx, plans)
    assert list(log.failed) == ["insumo:s-3"]
    assert log.failed["insumo:s-3"].startswith("a troca de unidade foi recusada: Este insumo já foi medido na contagem")
    stored = await _by_sku(db_session, cid, "S-3")
    assert (stored.id, stored.name, stored.unit) == (world["items"]["bread"], "Pão", "un")  # not even the name


@pytest.mark.parametrize(
    ("rows", "message"),
    [
        ([item_row("S-1", "Farinha", "kg"), item_row("s-1", "Farinha", "kg")], "linha 3: o SKU s-1 já está na linha 2."),
        ([item_row("S-1", "Farinha", "kg", unidade_nova="un")], "linha 2: a troca de kg para un precisa do fator_troca."),
        ([item_row("S-1", "Farinha", "kg", saldo_base_novo="1,5")], 'linha 2: saldo_base_novo "1,5" não é um número'),
        ([item_row("S-1", "Farinha", "kg", saldo_base_novo="1.5")], "linha 2: saldo_base_novo menos o saldo atual dá 1.5 g; em g a diferença precisa ser inteira."),
        ([item_row("S-1", "Farinha", "kg", preco_novo="5")], "linha 2: preco_novo sem preco_por."),
        ([item_row("S-1", "A", "kg", nome_novo="Pão"), item_row("S-2", "B", "kg", nome_novo="pao")], 'linha 3: o nome_novo "pao" já está na linha 2.'),
    ],
)
def test_a_wrong_plan_is_refused_before_anything(tmp_path, rows, message):
    path = tmp_path / "plano-insumos.csv"
    _write(path, ITEM_HEADER, rows)
    with pytest.raises(sc.PlanError) as refused:
        sc.read_item_plan(path)
    assert any(message in text for text in refused.value.messages), refused.value.messages


def test_the_reason_carries_the_day():
    from datetime import UTC, datetime

    assert sc.reason_of(datetime(2026, 12, 30, 1, 0, tzinfo=UTC)) == "Correção por planilha 29/12/2026"
    assert normalize_name("Cebola (duplicado)") != normalize_name("Cebola")


async def test_a_refused_price_holds_the_balance_and_is_reported(db_session, ctx, cid, world, plan_files, monkeypatch, tmp_path):
    """The price goes before the balance: when the system refuses it, the balance waits, and the CSV says why."""
    plans = plan_files(PLAN, RECIPES)

    async def refused(session, ctx, review, reason):
        if review.plan.sku == "S-1":
            raise sc.StepRefused("contagem aberta")
        return await sc._price(session, ctx, review, reason)

    monkeypatch.setitem(sc._ITEM_WRITERS, sc.Step.PRICE, refused)
    before = await sc.review_plan(db_session, ctx, *plans)
    log = await _apply(db_session, ctx, plans)
    assert log.failed == {"insumo:s-1": "preço recusado: contagem aberta"}
    assert log.done["insumo:s-1"] == ["nome"]
    flour = await _ledger(db_session, await _by_sku(db_session, cid, "S-1"))
    assert [line.movement_type for line in flour] == ["initial_balance"]

    after = await sc.review_plan(db_session, ctx, *plans)
    path = tmp_path / "resultado.csv"
    sc.write_outcome(path, before, after, log)
    rows = {row["sku"]: row for row in csv.DictReader(path.open(encoding="utf-8-sig"))}
    assert (rows["S-1"]["situacao"], rows["S-1"]["nome_antes"], rows["S-1"]["nome_depois"]) == ("pendente", "Farinha", "Farinha de trigo")
    assert (rows["S-1"]["pendente"], rows["S-1"]["motivo"]) == ("preço; saldo", "preço recusado: contagem aberta")
    assert (rows["S-3"]["situacao"], rows["S-3"]["unidade_antes"], rows["S-3"]["unidade_depois"]) == ("corrigido", "un", "g")
    assert (rows["S-3"]["saldo_base_antes"], rows["S-3"]["saldo_base_depois"]) == ("10", "500")
    assert rows["ficha Torrada"]["situacao"] == "corrigido"


def test_a_fraction_left_by_the_import_is_accepted_when_the_difference_is_whole(plan_files):
    """A balance of 0.2 g is legacy; the system takes whole grams on top of it."""
    [plan], _ = plan_files([item_row("S-1", "Farinha", "kg", saldo_base_atual="0.2", saldo_base_novo="100.2")])
    assert (plan.current_balance, plan.new_balance) == (Decimal("0.2"), Decimal("100.2"))
    with pytest.raises(sc.PlanError) as refused:
        plan_files([item_row("S-1", "Farinha", "kg", saldo_base_atual="0.2", saldo_base_novo="100")])
    assert refused.value.messages == [
        "plano-insumos.csv, linha 2: saldo_base_novo menos o saldo atual dá 99.8 g; em g a diferença precisa ser inteira."
    ]
    with pytest.raises(sc.PlanError) as converted:  # 0.5 un x 3 = 1.5 g, which the replacement rounds to 2 g
        plan_files([item_row("S-1", "Ovo", "un", unidade_nova="g", fator_troca="3", saldo_base_atual="0.5", saldo_base_novo="2.5")])
    assert converted.value.messages == [
        "plano-insumos.csv, linha 2: saldo_base_novo menos o saldo atual dá 0.5 g; em g a diferença precisa ser inteira."
    ]


async def test_a_fractional_balance_gets_its_whole_grams(db_session, ctx, cid, make_item, add_movement, plan_files):
    item = await make_item(name="Farinha", sku="S-1")
    await add_movement(item, quantity="0.2", total_value=Decimal("0.01"), unit_cost=Decimal("0.05"), average_cost_after=Decimal("0.05"))
    await db_session.commit()
    plans = plan_files([item_row("S-1", "Farinha", "kg", saldo_base_atual="0.2", custo_base_atual="0.05", saldo_base_novo="100.2")])
    assert (await _apply(db_session, ctx, plans)).failed == {}
    ledger = await _ledger(db_session, await _by_sku(db_session, cid, "S-1"))
    assert (ledger[-1].balance_after, ledger[-1].average_cost_after) == (Decimal("100.2"), Decimal("0.05"))
    lines = await _count_lines(db_session)
    assert dict((await _apply(db_session, ctx, plans)).done) == {} and await _count_lines(db_session) == lines


async def _without_shelf_life(db_session, make_recipe, make_item, add_line, onion_id):  # noqa: F811
    """Molho Sugo as a sub-recipe that has no shelf life: the system refuses any edit of its composition."""
    sauce = await db_session.get(Recipe, (await db_session.scalars(select(Recipe.id).where(Recipe.name == "Molho Sugo"))).one())
    sauce.name, sauce.normalized_name = "Molho Sugo antigo", "molho sugo antigo"
    recipe = await make_recipe("Molho Sugo", recipe_type="sub_recipe", with_shelf_life=False)
    await add_line(recipe, await db_session.get(InventoryItem, onion_id), "0.7", "kg", "700")
    await db_session.commit()


async def test_a_sub_recipe_without_shelf_life_is_skipped_in_the_report(db_session, ctx, cid, world, plan_files, make_recipe, make_item, add_line, tmp_path):  # noqa: F811
    await _without_shelf_life(db_session, make_recipe, make_item, add_line, world["items"]["onion"])
    plans = plan_files(PLAN, RECIPES)
    review = await sc.review_plan(db_session, ctx, *plans, previews=True)
    assert review.recipes[0].skip == "a ficha Molho Sugo é uma sub-receita sem validade cadastrada: cadastre a validade antes"
    skipped = {entry.plan.sku: entry.skip for entry in review.items if entry.skip}
    assert skipped == {"S-7": "aguarda a ficha Molho Sugo, que foi pulada", "S-8": 'o nome "Cebola" já é do insumo "Cebola" (SKU S-7)'}
    path = tmp_path / "resultado.csv"
    sc.write_outcome(path, review, await sc.review_plan(db_session, ctx, *plans), await _apply(db_session, ctx, plans))
    rows = {row["sku"]: row for row in csv.DictReader(path.open(encoding="utf-8-sig"))}
    assert (rows["S-7"]["situacao"], rows["S-7"]["motivo"]) == ("pulado", "aguarda a ficha Molho Sugo, que foi pulada")
    assert rows["S-8"]["motivo"] == 'o nome "Cebola" já é do insumo "Cebola" (SKU S-7)'


async def test_a_recipe_refused_while_writing_explains_the_items_it_holds(db_session, ctx, cid, world, plan_files, monkeypatch, tmp_path):
    plans = plan_files(PLAN, RECIPES)

    async def refused(session, ctx, review, reason):
        raise sc.StepRefused("a ficha mudou")

    monkeypatch.setattr(sc, "_move_recipe_line", refused)
    before = await sc.review_plan(db_session, ctx, *plans, previews=True)
    log = await _apply(db_session, ctx, plans)
    path = tmp_path / "resultado.csv"
    after = await sc.review_plan(db_session, ctx, *plans)
    sc.write_outcome(path, before, after, log, await sc.review_plan(db_session, ctx, *plans, failed=log.failed))
    rows = {row["sku"]: row for row in csv.DictReader(path.open(encoding="utf-8-sig"))}
    assert (rows["S-7"]["situacao"], rows["S-7"]["motivo"]) == ("pulado", "aguarda a ficha Molho Sugo, que foi pulada")
    assert rows["S-8"]["motivo"] == 'o nome "Cebola" já é do insumo "Cebola" (SKU S-7)'
    assert rows["ficha Molho Sugo"]["motivo"] == "ficha recusado: a ficha mudou"


async def test_the_report_csv_shows_what_is_foreseen(db_session, ctx, world, plan_files, tmp_path):
    review = await sc.review_plan(db_session, ctx, *plan_files(PLAN, RECIPES), previews=True)
    path = tmp_path / "relatorio.csv"
    sc.write_outcome(path, review, review)
    rows = {row["sku"]: row for row in csv.DictReader(path.open(encoding="utf-8-sig"))}
    assert "nome_previsto" in rows["S-1"] and "nome_depois" not in rows["S-1"]
    flour, bread, onion = rows["S-1"], rows["S-3"], rows["S-7"]
    assert (flour["nome_previsto"], flour["saldo_base_previsto"], flour["custo_base_previsto"]) == ("Farinha de trigo", "10007", "0.0063333")
    assert (bread["unidade_previsto"], bread["saldo_base_previsto"], bread["custo_base_previsto"]) == ("g", "500", "0.01")
    assert (onion["nome_previsto"], onion["status_previsto"]) == ("Cebola (duplicado)", "inativo")
