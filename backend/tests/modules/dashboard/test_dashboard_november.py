"""The Painel answers the numbers of the example the user approved (Dashboard 06 §10)."""

import pytest

from tests.modules.dashboard.november_world import COUNTS, buy, items, november  # noqa: F401
from tests.modules.stock_count.cycle_world import cmv_of, switch_sales

pytestmark = pytest.mark.anyio

NOVEMBER = {"period": "month", "month": "2026-11"}


@pytest.fixture(autouse=True)
def sales_are_on(monkeypatch):
    switch_sales(monkeypatch, True)


def values(block: dict, *names: str) -> tuple:
    return tuple(block[name] for name in names)


async def test_the_numbers_of_the_cycles(client, as_admin, get, november, monkeypatch):  # noqa: F811
    """Cases 01 to 10, 14 and 15: with the sales, without them and the last cycle alone."""
    october, first, second = november[1:]
    selected = (await get("/periods", **NOVEMBER))["selected"]
    assert values(selected, "cycles", "start_day", "end_day", "excluded") == (2, "2026-10-26", "2026-12-03", [])
    assert (selected["first_count"]["code"], selected["last_count"]["code"]) == (october["code"], second["code"])

    data = await get("/cmv", **NOVEMBER)

    assert data["summary"] == {"cmv": "43100.00", "stock_value": "20500.00", "purchases_value": "43400.00", "losses_value": "1500.00"}
    row = ("opening_value", "purchases_value", "closing_value", "cmv", "cmv_percent")
    assert [(each["group"]["name"], *values(each, *row)) for each in data["groups"]["rows"]] == [
        ("Carnes", "7700.00", "19400.00", "7400.00", "19700.00", "45.7"),
        ("Bebidas", "4100.00", "7600.00", "4500.00", "7200.00", "16.7"),
        ("Hortifrúti", "1900.00", "6800.00", "2100.00", "6600.00", "15.3"),
        ("Laticínios", "2100.00", "5900.00", "2100.00", "5900.00", "13.7"),
        ("Secos", "3100.00", "3700.00", "3300.00", "3500.00", "8.1"),
        ("Preparos", "1300.00", "0.00", "1100.00", "200.00", "0.5"),
    ]
    assert values(data["groups"]["total"], *row) == ("20200.00", "43400.00", "20500.00", "43100.00", "100.0")
    assert values(data["groups"]["rows"][-1], "produced_value", "left_value") == ("9100.00", "9300.00")
    assert {each["group"]["name"]: each["percent"] for each in data["stock"]["groups"]} == {
        "Carnes": "36.1", "Bebidas": "22.0", "Secos": "16.1", "Hortifrúti": "10.2", "Laticínios": "10.2", "Preparos": "5.4",
    }  # fmt: skip
    assert [(each["group"]["name"], each["purchases_value"]) for each in data["groups"]["outside"]] == [("Limpeza", "2300.00")]
    assert [values(each, "cause", "value") for each in data["losses"]["causes"]] == [
        ("spoiled", "520.00"), ("prep_error", "340.00"), ("unknown", "220.00"), ("dropped", "210.00"), ("other", "130.00"),
        ("contamination", "80.00"),
    ]  # fmt: skip
    parts = ("sales", "production", "losses", "adjustments", "unexplained", "total")
    assert values(data["path"], *parts) == ("29600.00", "9300.00", "1500.00", "0.00", "2700.00", "43100.00")
    result = ("cmv", "stock_value", "days", "cmv_percent", "forecast_percent", "above_forecast_percent")
    assert [(each["count"]["code"], *values(each, *result)) for each in data["results"]["cycles"] if not each["previous"]] == [
        (first["code"], "15900.00", "19600.00", 14, "31.7", "29.1", "8.2"),
        (second["code"], "27200.00", "20500.00", 24, "32.2", "28.8", "10.7"),
    ]
    assert values(data["results"]["total"], "cmv_percent", "forecast_percent", "above_forecast_percent") == ("32.0", "28.9", "9.8")

    last = await get("/cmv", period="last_cycle")
    assert tuple(last["summary"].values()) == ("27200.00", "20500.00", "28100.00", "1000.00")
    assert values(last["path"], *parts) == ("18390.00", "5900.00", "1000.00", "0.00", "1910.00", "27200.00")

    switch_sales(monkeypatch, False)
    off = await get("/cmv", **NOVEMBER)
    assert values(off["path"], *parts) == (None, "9300.00", "1500.00", "0.00", "32300.00", "43100.00")
    shown = [each for each in off["results"]["cycles"] if not each["previous"]]
    assert [values(each, "cmv", "days", "cmv_percent") for each in shown] == [("15900.00", 14, None), ("27200.00", 24, None)]
    assert (off["results"]["chart_unit"], off["summary"], off["groups"]) == ("money", data["summary"], data["groups"])
    count_screen = await cmv_of(client, as_admin, COUNTS[1], COUNTS[3])
    assert [cycle["total"] for cycle in count_screen["cycles"]] == ["15900.00", "27200.00"]


async def test_the_dishes_and_the_purchases(get, november):  # noqa: F811
    """Cases 11 to 13."""
    chart = await get("/dishes/chart", **NOVEMBER)

    assert values(chart, "source", "cycles", "cycles_with_sales", "out_of_chart") == ("sales", 2, 2, 0)
    assert {each["name"]: values(each, "sold", "cost", "cmv_percent") for each in chart["dishes"]} == {
        "Filé à parmegiana": ("312.000", "21.50", "34.7"), "Picanha na chapa": ("148.000", "38.00", "38.8"),
        "Risoto de camarão": ("121.000", "27.40", "34.7"), "Hambúrguer da casa": ("286.000", "11.20", "28.7"),
        "Salada Caesar": ("198.000", "8.10", "23.8"),
    }  # fmt: skip

    data = await get("/purchases", **NOVEMBER)

    prices = data["prices"]
    assert values(prices["comparison"], "kind", "first_month", "last_month") == ("previous_period", "2026-10", "2026-10")
    row = ("previous_price", "price", "change_percent", "quantity", "difference")
    assert [(each["item"]["name"], *values(each, *row)) for each in prices["rows"]] == [
        ("Filé mignon", "62.0000", "67.0000", "8.1", "84.000", "420.00"),
        ("Muçarela", "34.5000", "38.0000", "10.1", "60.000", "210.00"),
        ("Tomate", "6.2000", "8.1000", "30.6", "95.000", "180.50"),
    ]
    ring = data["suppliers"]
    assert [(each["supplier"]["name"], *values(each, "purchases_value", "percent", "overpaid_value")) for each in ring["rows"]] == [
        ("Boi Bom", "17200.00", "39.6", None), ("Distribuidora Norte", "7600.00", "17.5", "0.00"),
        ("Hortifrúti Serra", "6800.00", "15.7", None), ("Laticínios Vale", "5100.00", "11.8", "120.00"),
        ("Casa dos Grãos", "2600.00", "6.0", None),
    ]  # fmt: skip
    line = ("suppliers", "purchases_value", "percent")
    assert (values(ring["others"], *line), values(ring["without_supplier"], *line)) == ((3, "2200.00", "5.1"), (0, "1900.00", "4.4"))
    assert values(ring, "total", "overpaid_value", "overpaid_items_total") == ("43400.00", "120.00", 1)
    top = ring["top_overpaid"]
    assert (top["item"]["name"], *values(top, "price", "quantity", "reference_price", "overpaid_value")) == (
        "Muçarela", "39.0000", "40.000", "36.0000", "120.00",
    )  # fmt: skip
