"""Tech-spec 17: recipes use the operational parameters of the company (settings)."""

from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest

from src.modules.recipes.services.costing import compute_costs
from src.modules.settings.database.model import ParameterVersion
from tests.modules.recipes.conftest import RECIPES_URL, error
from tests.modules.recipes.test_recipe_costing import count_queries

pytestmark = pytest.mark.anyio

DEFAULTS_URL = f"{RECIPES_URL}/defaults"
COSTING_URL = f"{RECIPES_URL}/costing"


async def save_parameters(db_session, company, admin, **values) -> ParameterVersion:
    defaults = {
        "cmv_profitable_below": Decimal("28.00"),
        "cmv_alert_above": Decimal("35.00"),
        "margin_critical_below": Decimal("20.00"),
        "margin_target_above": Decimal("40.00"),
        "default_markup": Decimal("2.80"),
        "critical_stock_percent": 50,
        "expiring_soon_hours": 24,
    }
    version = ParameterVersion(
        company_id=company.id,
        created_by=admin.id,
        created_by_name=admin.name,
        effective_from=datetime.now(UTC) - timedelta(minutes=1),
        **(defaults | values),
    )
    db_session.add(version)
    await db_session.flush()
    return version


async def _detail(client, headers, recipe) -> dict:
    response = await client.get(f"{RECIPES_URL}/{recipe.id}", headers=headers)
    assert response.status_code == 200, response.text
    return response.json()["data"]


async def _names(client, headers, **params) -> list[str]:
    response = await client.get(RECIPES_URL, params=params, headers=headers)
    return [row["name"] for row in response.json()["data"]]


async def test_detail_uses_the_cmv_bands_of_the_company(client, db_session, as_admin, panel, company_a, admin_a):
    """Tech-spec 17 · case 3: Carpaccio has CMV 35.6%."""
    assert (await _detail(client, as_admin, panel["carpaccio"]))["financials"]["health"] == "alert"

    await save_parameters(
        db_session, company_a, admin_a[0], cmv_profitable_below=Decimal("30"), cmv_alert_above=Decimal("40")
    )

    assert (await _detail(client, as_admin, panel["carpaccio"]))["financials"]["health"] == "balanced"


async def test_list_health_filter_uses_the_bands_of_the_company(client, db_session, as_admin, panel, company_a, admin_a):
    """Tech-spec 17 · case 4."""
    await save_parameters(
        db_session, company_a, admin_a[0], cmv_profitable_below=Decimal("30"), cmv_alert_above=Decimal("40")
    )

    assert await _names(client, as_admin, health="alert") == []
    assert sorted(await _names(client, as_admin, health="balanced")) == ["Carpaccio", "Lasanha"]


async def test_costing_preview_uses_the_bands_of_the_company(client, db_session, as_admin, reference, company_a, admin_a):
    """Tech-spec 17 · case 5: the Pizza preview has CMV 21.1% and margin 63.4%."""
    await save_parameters(
        db_session,
        company_a,
        admin_a[0],
        cmv_profitable_below=Decimal("20"),
        cmv_alert_above=Decimal("30"),
        margin_target_above=Decimal("70"),
    )
    body = {
        "recipe_type": "final_dish",
        "items": [
            {"inventory_item_id": str(reference["sauce"].inventory_item_id), "unit": "kg", "gross_quantity": "0.200"},
            {"inventory_item_id": str(reference["mozzarella"].id), "unit": "g", "gross_quantity": "160"},
        ],
        "portions": 1,
        "labor_cost": "3.50",
        "additional_costs": "1.80",
        "other_fees": "1.20",
        "markup": "2.80",
        "menu_price": "42.00",
    }

    financials = (await client.post(COSTING_URL, json=body, headers=as_admin)).json()["data"]["financials"]

    assert (financials["health"], financials["margin_band"]) == ("balanced", "regular")


async def test_other_company_keeps_the_defaults(
    client, db_session, as_admin_b, company_a, company_b, admin_a, make_category, make_item, add_balance, make_recipe
):
    """Tech-spec 17 · case 6."""
    await save_parameters(
        db_session, company_a, admin_a[0], cmv_profitable_below=Decimal("30"), cmv_alert_above=Decimal("40")
    )
    beef = await make_item(company_b, await make_category(company_b, name="Carnes"), name="Filé")
    await add_balance(beef, 5000, Decimal("0.1"))
    carpaccio_b = await make_recipe(
        "Carpaccio B", company=company_b, lines=[(beef, 185)], menu_price=Decimal("52.00")
    )

    assert (await _detail(client, as_admin_b, carpaccio_b))["financials"]["health"] == "alert"


async def test_parameters_are_read_once_per_costing(db_session, ctx, panel, company_a, admin_a):
    """Tech-spec 17 · case 7."""
    await save_parameters(db_session, company_a, admin_a[0])
    ids = [panel[name].id for name in ("pizza", "carpaccio", "lasagna", "sauce")]

    with count_queries(db_session) as one:
        await compute_costs(db_session, ctx, ids[:1])
    with count_queries(db_session) as four:
        await compute_costs(db_session, ctx, ids)

    # One read by recipes (health bands) and one by inventory (stock levels of the items,
    # Inventory 27): fixed per call, never per recipe or item
    reads = [sum("settings_parameter_versions" in s for s in run) for run in (one, four)]
    assert reads == [2, 2]


async def test_costing_preview_reads_the_parameters_a_fixed_number_of_times(
    client, db_session, as_admin, reference
):
    """Tech-spec 17 · case 7 (preview): the bands are read once and reused; the inventory
    reads its limits per batch of items (Inventory 27). Nothing grows with the lines."""

    def body(*items) -> dict:
        lines = [{"inventory_item_id": str(item.id), "unit": "g", "gross_quantity": "100"} for item in items]
        return {"recipe_type": "final_dish", "items": lines, "portions": 1, "markup": "2.80", "menu_price": "42.00"}

    reads = []
    for items in ((reference["mozzarella"],), (reference["mozzarella"], reference["tomato"], reference["onion"])):
        with count_queries(db_session) as statements:
            response = await client.post(COSTING_URL, json=body(*items), headers=as_admin)
        assert response.status_code == 200
        reads.append(sum("settings_parameter_versions" in statement for statement in statements))

    assert reads[0] == reads[1] <= 3


@pytest.mark.parametrize("role", ["admin", "stockist"])
async def test_defaults_route_returns_the_markup_in_force(
    client, db_session, headers_of, company_a, admin_a, role
):
    """Tech-spec 17 · case 8."""
    first = await client.get(DEFAULTS_URL, headers=headers_of[role])
    await save_parameters(db_session, company_a, admin_a[0], default_markup=Decimal("3.1"))
    second = await client.get(DEFAULTS_URL, headers=headers_of[role])

    assert first.status_code == 200
    assert first.json()["data"] == {"default_markup": "2.80"}
    assert second.json()["data"] == {"default_markup": "3.10"}
    assert second.headers["cache-control"] == "no-store"


async def test_defaults_route_is_forbidden_to_the_cook(client, as_cook):
    """Tech-spec 17 · case 9."""
    response = await client.get(DEFAULTS_URL, headers=as_cook)

    assert response.status_code == 403
    assert error(response)["code"] == "FORBIDDEN_ROLE"
