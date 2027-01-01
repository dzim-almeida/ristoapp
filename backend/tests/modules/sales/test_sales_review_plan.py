"""The shared plan of a posting (Sales 05 §10, cases 01 to 14)."""

from decimal import Decimal

import pytest
from pydantic import ValidationError

from src.core.errors import AppError
from src.modules.sales.schemas.postings import PostingRequest
from src.modules.sales.services.planning import build_plan
from tests.modules.sales.conftest import file_body, manual_body, recipe_line, resale_line, sold

pytestmark = pytest.mark.anyio


async def plan_of(db_session, ctx, body: dict):
    return await build_plan(db_session, ctx, PostingRequest.model_validate(body))


def needs(plan, kitchen) -> dict[str, Decimal]:
    names = {kitchen[key].id: key for key in ("farinha", "queijo", "molho", "coca")}
    return {names[request.item_id]: request.quantity for request in plan.requests}


async def test_the_recipe_formula(db_session, ctx, kitchen, link_recipe):
    """Case 01."""
    await link_recipe("1577", kitchen["pizza"])

    plan = await plan_of(db_session, ctx, file_body(sold("001577", "PIZZA GRANDE", "24")))

    assert needs(plan, kitchen) == {"farinha": Decimal(7200), "queijo": Decimal(4800), "molho": Decimal(1920)}


async def test_a_fraction_of_dishes(db_session, ctx, kitchen):
    """Case 02."""
    plan = await plan_of(db_session, ctx, manual_body(recipe_line(kitchen["pizza"], "6.5")))

    assert needs(plan, kitchen) == {"farinha": Decimal(1950), "queijo": Decimal(1300), "molho": Decimal(520)}


async def test_summed_per_item(db_session, ctx, kitchen, link_recipe):
    """Case 03."""
    await link_recipe("1", kitchen["pizza"])
    await link_recipe("2", kitchen["half"])

    plan = await plan_of(db_session, ctx, file_body(sold("1", "PIZZA GRANDE", "24"), sold("2", "1/2 PIZZA GRANDE", "10")))

    assert needs(plan, kitchen) == {"farinha": Decimal(8700), "queijo": Decimal(5800), "molho": Decimal(2320)}


async def test_the_old_yield_of_a_dish_is_out_of_the_math(db_session, ctx, kitchen):
    """Case 04, revised by Sales 24 §6.3: one sold is one portion, whatever the yield_base."""
    plan = await plan_of(db_session, ctx, manual_body(recipe_line(kitchen["old"], "3")))

    assert needs(plan, kitchen) == {"farinha": Decimal(1800)}


async def test_a_resale_item_is_one_to_one(db_session, ctx, kitchen):
    """Case 05."""
    plan = await plan_of(db_session, ctx, manual_body(resale_line(kitchen["coca"], "30")))

    assert needs(plan, kitchen) == {"coca": Decimal(30)}


async def test_the_plan_is_unrounded(db_session, ctx, kitchen, make_recipe):
    """Case 06: expected_lines rounds once."""
    a = await make_recipe("Prato A", lines=[(kitchen["farinha"], "33.3333")])
    b = await make_recipe("Prato B", lines=[(kitchen["farinha"], "0.4")])

    plan = await plan_of(db_session, ctx, manual_body(recipe_line(a, "3"), recipe_line(b, "1")))

    assert needs(plan, kitchen) == {"farinha": Decimal("100.3999")}


async def test_ignored_products_expect_nothing(db_session, ctx, kitchen, link_recipe, make_link):
    """Case 07."""
    await link_recipe("1", kitchen["pizza"])
    await make_link(key="2", code="2", name="RODIZIO")

    plan = await plan_of(db_session, ctx, file_body(sold("1", "PIZZA GRANDE", "1"), sold("2", "RODIZIO", "5")))

    assert set(needs(plan, kitchen)) == {"farinha", "queijo", "molho"}
    assert [p.target_kind for p in plan.products] == ["recipe", "ignore"]


async def test_only_ignored_is_nothing_to_post(db_session, ctx, kitchen, make_link):
    """Case 08."""
    await make_link(key="2", code="2", name="RODIZIO")

    with pytest.raises(AppError) as raised:
        await plan_of(db_session, ctx, file_body(sold("2", "RODIZIO", "5")))

    assert raised.value.code == "NOTHING_TO_POST"


async def test_unlinked_products(db_session, ctx, kitchen):
    """Case 09."""
    with pytest.raises(AppError) as one:
        await plan_of(db_session, ctx, file_body(sold("001577", "PIZZA", "1")))
    with pytest.raises(AppError) as many:
        await plan_of(db_session, ctx, file_body(*(sold(str(n), f"P{n}", "1") for n in range(1, 26))))

    assert (one.value.code, [d.message for d in one.value.details]) == ("PRODUCT_NOT_LINKED", ["001577"])
    assert len(many.value.details) == 20


async def test_coverage(db_session, ctx, kitchen, link_recipe, make_link):
    """Case 10."""
    for code in ("1", "3", "4"):
        await link_recipe(code, kitchen["pizza"])
    await make_link(key="2", code="2", name="RODIZIO")
    rows = [sold("1", "A", "10", "100.00"), sold("2", "B", "5", "50.00"), sold("3", "C", "3", "30.00"), sold("4", "D", "2", None)]

    plan = await plan_of(db_session, ctx, file_body(*rows))

    revenue, units = plan.coverage.revenue, plan.coverage.units
    assert (revenue.covered, revenue.total, revenue.percent) == (Decimal(130), Decimal(180), Decimal("72.2"))
    assert (units.covered, units.total, units.percent) == (Decimal(15), Decimal(20), Decimal("75.0"))


async def test_the_manual_entry(db_session, ctx, kitchen):
    """Case 11."""
    plan = await plan_of(db_session, ctx, manual_body(recipe_line(kitchen["pizza"], "2"), resale_line(kitchen["coca"], "3")))

    assert (plan.coverage.units.percent, plan.coverage.revenue.percent) == (Decimal("100.0"), None)
    assert [(p.code, p.key, p.name) for p in plan.products] == [(None, None, "Pizza Grande"), (None, None, "Coca Lata")]
    assert plan.products[0].recipe_name == "Pizza Grande"


@pytest.mark.parametrize("case", ["inactive", "sub_recipe", "grams", "not_resale", "twice"])
async def test_manual_targets(db_session, ctx, kitchen, make_recipe, make_item, case):
    """Case 12."""
    if case == "inactive":
        line, expected = recipe_line(await make_recipe("Antiga", is_active=False), "1"), ("LINK_TARGET_INVALID", "lines.1.recipe_id")
    elif case == "sub_recipe":
        line, expected = recipe_line(await make_recipe("Molho", recipe_type="sub_recipe"), "1"), ("LINK_TARGET_INVALID", "lines.1.recipe_id")
    elif case == "grams":
        line, expected = resale_line(await make_item(name="Chopp", is_resale=True), "1"), ("LINK_TARGET_INVALID", "lines.1.item_id")
    elif case == "not_resale":
        item = await make_item(name="Suco", base_unit="un", unit="un", min_stock=Decimal(1), max_stock=Decimal(9))
        line, expected = resale_line(item, "1"), ("LINK_TARGET_INVALID", "lines.1.item_id")
    else:
        line, expected = recipe_line(kitchen["pizza"], "2"), ("DUPLICATED_LINE", "lines.1")

    with pytest.raises(AppError) as raised:
        await plan_of(db_session, ctx, manual_body(recipe_line(kitchen["pizza"], "1"), line))

    assert (raised.value.code, raised.value.field) == expected


async def test_inactive_targets_still_count(db_session, ctx, kitchen, link_recipe, make_link):
    """Case 13."""
    await link_recipe("1", kitchen["pizza"])
    await make_link(key="2", code="2", name="COCA", target_kind="resale_item", item_id=kitchen["coca"].id)
    kitchen["pizza"].is_active = False
    kitchen["coca"].is_active = False
    await db_session.flush()

    plan = await plan_of(db_session, ctx, file_body(sold("1", "PIZZA", "1"), sold("2", "COCA", "2")))

    assert sorted((w.code, w.name) for w in plan.warnings) == [("ITEM_INACTIVE", "Coca Lata"), ("RECIPE_INACTIVE", "Pizza Grande")]
    assert needs(plan, kitchen)["coca"] == Decimal(2)


@pytest.mark.parametrize(
    "body",
    [
        {**file_body(sold("1", "P", "1")), "file": None},
        {**manual_body(), "rows": [sold("1", "P", "1")]},
        manual_body(),
    ],
)
def test_the_body_matches_the_source(body):
    """Case 14."""
    with pytest.raises(ValidationError):
        PostingRequest.model_validate(body)
