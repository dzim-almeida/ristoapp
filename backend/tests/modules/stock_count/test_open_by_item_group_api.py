"""Opening a count by item group: every scope divided into cards (Stock-Count 52 §10, cases 01 to 14 and 17 to 20).
"Card" is the group frozen in the execution (remodeling decision 189); "group" is the inventory item group."""

import uuid

import pytest

from tests.modules.stock_count.conftest import STOCK_COUNT_URL, error, start_count
from tests.modules.stock_count.test_card_access_api import items_of, measure
from tests.modules.stock_count.test_card_submit_api import submit_url
from tests.modules.stock_count.test_cmv_complete_count_api import (
    complete_count,
    pantry,  # noqa: F401
    set_cmv,
)
from tests.modules.stock_count.test_count_name_card_responsible_api import drinks  # noqa: F401
from tests.modules.team.conftest import create_member

pytestmark = pytest.mark.anyio

EXECUTIONS_URL = f"{STOCK_COUNT_URL}/executions"


async def open_groups(client, headers, groups, **extra):
    body = {"name": "Por grupos", "scope": "item_groups", "item_group_ids": [str(group.id) for group in groups], "start": True}
    return await client.post(EXECUTIONS_URL, json=body | extra, headers=headers)


def cards_of(execution: dict) -> list[tuple[str, int]]:
    return [(card["name"], card["total"]) for card in sorted(execution["groups"], key=lambda card: card["position"])]


def responsibles_of(execution: dict) -> dict[str, str]:
    return {card["name"]: card["responsible"]["name"] for card in execution["groups"]}


async def detail_of(client, headers, execution: dict) -> dict:
    response = await client.get(f"{EXECUTIONS_URL}/{execution['id']}", headers=headers)
    assert response.status_code == 200, response.text
    return response.json()["data"]


async def test_the_complete_count_has_a_card_per_cmv_group_with_the_responsible_of_the_count(client, as_admin, drinks):
    """Case 01."""
    response = await complete_count(client, as_admin)

    data = response.json()["data"]
    assert response.status_code == 201, response.text
    assert cards_of(data) == [("Bebidas", 1), ("Secos", 2)]
    assert responsibles_of(data) == {"Bebidas": "Admin A", "Secos": "Admin A"}


async def test_item_groups_hold_the_items_of_groups_that_count_or_not_in_the_cmv(client, as_admin, pantry):  # noqa: F811
    """Case 02: "Limpeza" is out of the CMV and still can be counted by choosing it."""
    response = await open_groups(client, as_admin, [pantry["secos"], pantry["limpeza"]])

    data = response.json()["data"]
    assert response.status_code == 201, response.text
    assert cards_of(data) == [("Limpeza", 1), ("Secos", 2)]
    assert data["scope"] == "item_groups"
    assert data["progress"]["total"] == 3


async def test_an_inactive_item_enters_only_with_a_balance(client, as_admin, pantry, make_item, add_balance):  # noqa: F811
    """Case 03."""
    stopped = await make_item(name="Fubá", group=pantry["secos"], category=pantry["grains"], is_active=False)
    await add_balance(stopped, 1000)
    await make_item(name="Lentilha", group=pantry["secos"], category=pantry["grains"], is_active=False)

    execution = (await open_groups(client, as_admin, [pantry["secos"]])).json()["data"]

    names = [row["item"]["name"] for row in await items_of(client, as_admin, execution)]
    assert names == ["Arroz", "Feijão", "Fubá"]


async def test_a_group_without_countable_items_makes_no_card(client, as_admin, pantry, make_item_group, make_item):  # noqa: F811
    """Case 04."""
    empty = await make_item_group(name="Vazio")
    await make_item(name="Velho", group=empty, category=pantry["grains"], is_active=False)

    one = await open_groups(client, as_admin, [empty, pantry["secos"]])
    none = await open_groups(client, as_admin, [empty])

    assert cards_of(one.json()["data"]) == [("Secos", 2)]
    assert (none.status_code, error(none)["code"]) == (422, "SELECTION_EMPTY")


async def test_an_unknown_or_foreign_group_is_invalid(client, as_admin, pantry, make_item_group, company_b):  # noqa: F811
    """Case 05."""
    theirs = await make_item_group(company_b, name="Deles")

    for ids in ([str(theirs.id)], [str(uuid.uuid4())], [str(pantry["secos"].id), str(theirs.id)]):
        response = await client.post(
            EXECUTIONS_URL, json={"name": "Por grupos", "scope": "item_groups", "item_group_ids": ids}, headers=as_admin
        )
        assert (response.status_code, error(response)["code"], error(response)["field"]) == (
            422, "SELECTION_INVALID", "item_group_ids",
        ), ids  # fmt: skip


async def test_a_repeated_group_is_a_validation_error(client, as_admin, pantry):  # noqa: F811
    """Case 06."""
    group = str(pantry["secos"].id)

    response = await client.post(
        EXECUTIONS_URL, json={"name": "Por grupos", "scope": "item_groups", "item_group_ids": [group, group]}, headers=as_admin
    )

    assert (response.status_code, error(response)["code"]) == (422, "VALIDATION_ERROR")


async def test_a_count_of_items_has_a_card_per_item_group(client, as_admin, pantry, drinks):  # noqa: F811
    """Case 07."""
    execution, rows = await start_count(client, as_admin, [pantry["rice"], drinks, pantry["beans"]])

    assert cards_of(execution) == [("Bebidas", 1), ("Secos", 2)]
    by_card = {card["name"]: card["id"] for card in execution["groups"]}
    listed = await items_of(client, as_admin, execution, group_id=by_card["Secos"])
    assert [row["item"]["name"] for row in listed] == ["Arroz", "Feijão"]
    assert len(rows) == 3


async def test_the_old_scopes_are_refused(client, as_admin, pantry, make_group):  # noqa: F811
    """Case 08."""
    group = await make_group("Antigo")
    bodies = [
        {"scope": "categories", "category_ids": [str(pantry["grains"].id)]},
        {"scope": "groups", "group_ids": [str(group.id)]},
    ]
    for body in bodies:
        response = await client.post(EXECUTIONS_URL, json={"name": "Antigo"} | body, headers=as_admin)
        assert (response.status_code, error(response)["code"]) == (422, "VALIDATION_ERROR"), body


async def test_without_a_cmv_group_the_error_of_the_body_comes_first(client, as_admin, pantry, db_session, company_a):  # noqa: F811
    """Case 09 (decision 198)."""
    await set_cmv(db_session, company_a, False)

    nameless = await client.post(EXECUTIONS_URL, json={"scope": "all"}, headers=as_admin)
    named = await client.post(EXECUTIONS_URL, json={"scope": "all", "name": "Completa"}, headers=as_admin)

    assert [d["field"] for d in error(nameless)["details"]] == ["name"]
    assert (named.status_code, error(named)["code"]) == (422, "COUNT_NO_CMV_GROUPS")


async def test_a_cook_can_be_the_responsible_of_a_card(client, as_admin, pantry, drinks, cook_a):  # noqa: F811
    """Case 10."""
    response = await client.post(
        EXECUTIONS_URL,
        json={
            "name": "Por grupos", "scope": "all", "start": True,
            "cards": [{"item_group_id": str(pantry["secos"].id), "responsible_id": str(cook_a[0].id)}],
        },
        headers=as_admin,
    )  # fmt: skip

    assert response.status_code == 201, response.text
    assert responsibles_of(response.json()["data"]) == {"Bebidas": "Admin A", "Secos": "Cozinheiro A"}


async def test_cards_must_point_at_a_card_of_the_count_once(client, as_admin, pantry, drinks, make_item_group, admin_a):  # noqa: F811
    """Case 11: a group that does not become a card, an unknown one and a repeated one are invalid."""
    empty = await make_item_group(name="Vazio")
    secos = str(pantry["secos"].id)
    me = str(admin_a[0].id)

    for cards in (
        [{"item_group_id": str(empty.id), "responsible_id": me}],
        [{"item_group_id": str(uuid.uuid4()), "responsible_id": me}],
        [{"item_group_id": secos, "responsible_id": me}, {"item_group_id": secos, "responsible_id": me}],
    ):
        response = await client.post(
            EXECUTIONS_URL, json={"name": "Por grupos", "scope": "all", "cards": cards}, headers=as_admin
        )
        assert (response.status_code, error(response)["code"], error(response)["field"]) == (
            422, "SELECTION_INVALID", "cards",
        ), cards  # fmt: skip


async def test_the_responsible_of_a_card_must_be_active_and_of_the_company(
    client, as_admin, pantry, db_session, company_a, company_b  # noqa: F811
):
    """Case 12."""
    gone, _ = await create_member(db_session, company_a, name="Saiu", role="stockist", is_active=False)
    outsider, _ = await create_member(db_session, company_b, name="De fora", role="stockist")

    for person in (gone, outsider):
        response = await client.post(
            EXECUTIONS_URL,
            json={
                "name": "Por grupos", "scope": "all",
                "cards": [{"item_group_id": str(pantry["secos"].id), "responsible_id": str(person.id)}],
            },
            headers=as_admin,
        )  # fmt: skip
        assert (response.status_code, error(response)["code"], error(response)["field"]) == (
            422, "CARD_RESPONSIBLE_INVALID", "cards",
        )  # fmt: skip


async def test_a_stockist_cannot_give_a_card_to_someone_else(client, as_stockist, pantry, admin_a, stockist_a):  # noqa: F811
    """Case 13."""
    secos = str(pantry["secos"].id)

    other = await client.post(
        EXECUTIONS_URL,
        json={"name": "Por grupos", "scope": "all", "cards": [{"item_group_id": secos, "responsible_id": str(admin_a[0].id)}]},
        headers=as_stockist,
    )
    himself = await client.post(
        EXECUTIONS_URL,
        json={"name": "Por grupos", "scope": "all", "cards": [{"item_group_id": secos, "responsible_id": str(stockist_a[0].id)}]},
        headers=as_stockist,
    )

    assert (other.status_code, error(other)["code"]) == (403, "EXECUTION_ACTION_FORBIDDEN")
    assert himself.status_code == 201, himself.text


async def test_the_preview_shows_the_item_groups_and_who_responds_by_default(client, as_admin, pantry, drinks, db_session):  # noqa: F811
    """Case 14: the preview writes nothing."""
    from sqlalchemy import func, select

    from src.modules.stock_count.database.model import StockCountExecution

    body = {"scope": "item_groups", "item_group_ids": [str(pantry["secos"].id), str(drinks.group_id)]}

    response = await client.post(f"{EXECUTIONS_URL}/preview", json=body, headers=as_admin)

    data = response.json()["data"]
    assert response.status_code == 200, response.text
    assert [(g["id"], g["name"], g["item_count"], g["responsible"]["name"]) for g in data["groups"]] == [
        (str(drinks.group_id), "Bebidas", 1, "Admin A"),
        (str(pantry["secos"].id), "Secos", 2, "Admin A"),
    ]
    assert await db_session.scalar(select(func.count()).select_from(StockCountExecution)) == 0


async def test_the_flow_of_a_count_by_item_groups(client, as_admin, as_cook, as_stockist, pantry, drinks, cook_a, stockist_a):  # noqa: F811
    """Case 17: the admin opens, the cook measures and sends his card, the stockist the other, the admin finalizes."""
    response = await client.post(
        EXECUTIONS_URL,
        json={
            "name": "Por grupos", "scope": "item_groups", "start": True,
            "item_group_ids": [str(pantry["secos"].id), str(drinks.group_id)],
            "cards": [
                {"item_group_id": str(pantry["secos"].id), "responsible_id": str(cook_a[0].id)},
                {"item_group_id": str(drinks.group_id), "responsible_id": str(stockist_a[0].id)},
            ],
        },
        headers=as_admin,
    )  # fmt: skip
    assert response.status_code == 201, response.text
    execution = response.json()["data"]
    cards = {card["name"]: card["id"] for card in execution["groups"]}
    rows = {row["item"]["name"]: row for row in await items_of(client, as_admin, execution)}

    for headers, names, card in ((as_cook, ["Arroz", "Feijão"], "Secos"), (as_stockist, ["Suco"], "Bebidas")):
        for name in names:
            measured = await measure(client, headers, execution, rows[name])
            assert measured.status_code == 200, measured.text
        sent = await client.post(submit_url(execution, cards[card]), headers=headers)
        assert sent.status_code == 200, sent.text
    finalized = await client.post(f"{EXECUTIONS_URL}/{execution['id']}/submit", headers=as_admin)

    assert (finalized.status_code, finalized.json()["data"]["status"]) == (200, "awaiting_validation")


async def test_a_count_of_items_that_covers_every_cmv_item_is_a_closing(client, as_admin, pantry, drinks):  # noqa: F811
    """Case 18 (regression of Stock-Count 29)."""
    execution, _ = await start_count(client, as_admin, [pantry["rice"], pantry["beans"], drinks])

    assert execution["kind"] == "closing"
    assert cards_of(execution) == [("Bebidas", 1), ("Secos", 2)]


async def test_another_company_ids_are_invalid(client, as_admin_b, pantry, drinks, admin_b, company_b, make_item_group, make_item, make_category):  # noqa: F811
    """Case 20: the groups and the people of company A, seen from company B."""
    group_b = await make_item_group(company_b, name="Secos B")
    await make_item(company_b, group=group_b, category=await make_category(company_b, name="Seca B"), name="Arroz B")

    by_group = await client.post(
        EXECUTIONS_URL,
        json={"name": "Por grupos", "scope": "item_groups", "item_group_ids": [str(pantry["secos"].id)]},
        headers=as_admin_b,
    )
    by_card = await client.post(
        EXECUTIONS_URL,
        json={
            "name": "Por grupos", "scope": "item_groups", "item_group_ids": [str(group_b.id)],
            "cards": [{"item_group_id": str(pantry["secos"].id), "responsible_id": str(admin_b[0].id)}],
        },
        headers=as_admin_b,
    )  # fmt: skip

    assert (by_group.status_code, error(by_group)["code"], error(by_group)["field"]) == (422, "SELECTION_INVALID", "item_group_ids")
    assert (by_card.status_code, error(by_card)["code"], error(by_card)["field"]) == (422, "SELECTION_INVALID", "cards")
