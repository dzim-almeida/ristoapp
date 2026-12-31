"""Pairing rules, pure functions (Sales 03 §10, cases 01 to 14)."""

import uuid
from decimal import Decimal

import pytest

from src.core.errors import AppError
from src.modules.inventory.public import ItemListOut, Unit
from src.modules.recipes.public import RecipeListOut
from src.modules.sales.schemas.links import ProductOut, ProductRowIn
from src.modules.sales.services import pairing
from src.modules.sales.services.similarity import best_match, trigram_similarity, trigrams
from tests.modules.sales.test_sales_import_reading import CSV_SAMPLE, _parsed

RECIPES = ["Pizza Grande", "Parmegiana de Frango", "Risotto de Camarão", "Lasanha Bolonhesa"]


def recipe(name: str, code: str = "REC-001") -> RecipeListOut:
    return RecipeListOut.model_construct(id=uuid.uuid4(), code=code, name=name, is_active=True)


def fichas() -> list[RecipeListOut]:
    return [recipe(name, f"REC-{index:03d}") for index, name in enumerate(RECIPES, start=1)]


def best(name: str, recipes: list[RecipeListOut]) -> tuple[RecipeListOut, Decimal] | None:
    found = best_match(trigrams(name), pairing.recipe_candidates(recipes))
    return None if found is None else (found[0].target, found[1])


def suggestion_of(name: str, recipes: list[RecipeListOut], items: list | None = None):
    candidates = pairing.recipe_candidates(recipes) + pairing.item_candidates(items or [])
    return pairing.name_suggestion(name, candidates)


def item(name: str) -> ItemListOut:
    return ItemListOut.model_construct(id=uuid.uuid4(), name=name, unit=Unit.UN, is_active=True)


def row(code: str = "1", name: str = "Produto", quantity: str = "1", unit_price: str | None = None, revenue: str | None = None) -> ProductRowIn:
    return ProductRowIn(code=code, name=name, quantity=quantity, unit_price=unit_price, revenue=revenue)


def product(status: str, quantity: str, revenue: str | None, no_value: bool = False, name: str = "P", key: str = "1") -> ProductOut:
    return ProductOut(
        code=key, key=key, name=name, quantity=Decimal(quantity), unit_price=None,
        revenue=Decimal(revenue) if revenue else None, no_value=no_value, status=status, link=None, suggestion=None,
    )  # fmt: skip


@pytest.mark.parametrize(
    ("a", "b", "expected"),
    [
        ("PIZZA GRANDE", "Pizza Grande", "1.000"),
        ("Parmegiana Frango", "Parmegiana de Frango", "0.857"),
        ("Risoto camarao", "Risotto de Camarão", "0.700"),
        ("CALABRESA G", "Calabresa Grande", "0.611"),
        ("Lasanha", "Lasanha Bolonhesa", "0.444"),
        ("COCA COLA LATA", "Pizza Grande", "0.000"),
    ],
)
def test_trigram_similarity(a, b, expected):
    """Case 01."""
    assert trigram_similarity(a, b) == Decimal(expected)


def test_two_empty_names():
    """Case 02."""
    assert trigram_similarity("", "") == Decimal("0.000")


def test_suggest_the_closest_recipe():
    """Case 03."""
    found, similarity = best("PARMEGIANA FRANGO", fichas())

    assert (found.name, similarity) == ("Parmegiana de Frango", Decimal("0.857"))


def test_a_tie_goes_to_the_shorter_code():
    """Case 04."""
    found, _ = best("Pizza", [recipe("Pizza", "REC-1000"), recipe("Pizza", "REC-002")])

    assert found.code == "REC-002"


def test_nothing_close_enough():
    """Case 05."""
    assert best("COCA COLA LATA", fichas()) is None


def test_the_pairing_order():
    """Case 06."""
    products = [
        product("pending", "5", None, no_value=True, key="a"),
        product("pending", "9", None, no_value=True, key="b"),
        product("pending", "4", "200", key="c"),
        product("pending", "6", "200", key="d"),
        product("pending", "99", "50", key="e"),
    ]

    ordered = sorted(products, key=pairing.ordering_key)

    assert [p.key for p in ordered] == ["b", "a", "d", "c", "e"]


def test_coverage_by_revenue_and_units():
    """Case 07."""
    products = [
        product("linked", "10", "100", key="a"),
        product("pending", "5", "50", key="b"),
        product("ignored", "5", "50", key="c"),
        product("linked", "1", None, no_value=True, key="d"),
    ]

    result = pairing.coverage(products)

    assert (result.revenue.covered, result.revenue.total, result.revenue.percent) == (Decimal(100), Decimal(200), Decimal("50.0"))
    assert (result.units.covered, result.units.total, result.units.percent) == (Decimal(11), Decimal(21), Decimal("52.4"))


def test_coverage_without_totals():
    """Case 08."""
    result = pairing.coverage([product("pending", "1", None, no_value=True)])

    assert (result.revenue.percent, result.units.percent) == (None, Decimal("0.0"))
    assert pairing.coverage([]).units.percent is None


def test_repeated_keys_refuse_the_list():
    """Case 09."""
    with pytest.raises(AppError) as raised:
        pairing.check_keys([row("001577"), row("1577")])

    assert raised.value.code == "IMPORT_DUPLICATED_CODES"


def test_ignore_suggestions():
    """Case 10."""
    assert pairing.ignore_suggestion(row(unit_price="0.01")).reason == "PLACEHOLDER_PRICE"
    assert pairing.ignore_suggestion(row(name="(RISOTTO)")).reason == "PLACEHOLDER_NAME"
    assert pairing.ignore_suggestion(row(name="Risotto", unit_price="0.02")) is None


def test_the_sample_without_links():
    """Case 11."""
    parsed, _ = _parsed(CSV_SAMPLE, ".csv")
    rows = [row(r.code, r.name, str(r.quantity), str(r.unit_price) if r.unit_price else None, str(r.revenue) if r.revenue else None) for r in parsed]

    reasons = [s.reason for s in (pairing.ignore_suggestion(r) for r in rows) if s is not None]

    assert (reasons.count("PLACEHOLDER_PRICE"), reasons.count("PLACEHOLDER_NAME")) == (5, 3)
    assert sum(1 for r in rows if pairing.is_no_value(r)) == 15


@pytest.mark.parametrize(
    ("similarity", "confidence"),
    [("0.800", "high"), ("0.799", "review"), ("0.400", "review"), ("0.399", None)],
)
def test_confidence_thresholds(monkeypatch, similarity, confidence):
    """Case 12."""
    target = recipe("Alvo")
    monkeypatch.setattr("src.modules.sales.services.similarity.set_similarity", lambda a, b: Decimal(similarity))

    suggestion = suggestion_of("Outro nome", [target])

    assert (suggestion.confidence if suggestion else None) == confidence


def test_half_portions_have_no_special_rule():
    """Case 13."""
    half = suggestion_of("1/2 PIZZA GRANDE", fichas())
    two_flavours = suggestion_of("PIZZA GRANDE 2 SABORES", fichas())

    assert (half.similarity, half.confidence) == (Decimal("0.765"), "review")
    assert (two_flavours.similarity, two_flavours.confidence) == (Decimal("0.565"), "review")


def test_no_value():
    """Case 14."""
    assert pairing.is_no_value(row()) is True
    assert pairing.is_no_value(row(revenue="10.00")) is False


@pytest.mark.parametrize(
    ("name", "recipes", "items", "kind"),
    [
        ("COCA COLA LATA", ["Pizza Grande"], ["Coca-Cola lata"], "resale_item"),
        ("COCA COLA LATA", ["Coca Cola Lata"], ["Coca Cola Lata"], "recipe"),  # a tie goes to the dish
        ("SUCO DE UVA", ["Suco de Uva Integral Grande"], ["Suco de Uva"], "resale_item"),
    ],
)
def test_the_best_of_recipes_and_resale_items(name, recipes, items, kind):
    """Sales 34 · cases 01, 03 and 04."""
    suggestion = suggestion_of(name, [recipe(n) for n in recipes], [item(n) for n in items])

    assert (suggestion.kind, suggestion.confidence) == (kind, "high")
    assert (suggestion.recipe is None, suggestion.item is None) == (kind != "recipe", kind != "resale_item")


def test_ties_between_items_go_to_the_shorter_name():
    """Sales 34 · §6.1."""
    found = best_match(trigrams("Agua"), pairing.item_candidates([item("Agua  "), item("Agua")]))

    assert found[0].name == "Agua"
