"""CMV option of the item groups (Inventory 50 §4 and §6; §10, cases 01 to 14)."""

import pytest
from src.modules.inventory.public import has_cmv_group, list_cmv_countable_item_ids
from src.modules.inventory.services import groups as group_service
from tests.modules.inventory.conftest import error

pytestmark = pytest.mark.anyio

BASE = "/api/v1/inventory/groups"


async def _group_audits(audit_rows, company) -> list:
    return [row for row in await audit_rows(company) if row.entity_type == "group"]


async def _cmv_flag(client, headers, group) -> bool:
    return (await client.get(f"{BASE}/{group.id}", headers=headers)).json()["data"]["counts_in_cmv"]


# --- the option starts marked ----------------------------------------------------------------


async def test_created_group_starts_counting_in_the_cmv(client, as_admin):
    """Inventory 50 · case 01 (D3)."""
    response = await client.post(BASE, json={"name": "Secos"}, headers=as_admin)

    assert response.status_code == 201
    assert response.json()["data"]["counts_in_cmv"] is True


async def test_system_production_group_starts_counting_in_the_cmv(db_session, count_ctx):
    """Inventory 50 · case 02."""
    group = await group_service.production_group(db_session, count_ctx)
    await db_session.refresh(group)

    assert group.is_system is True
    assert group.counts_in_cmv is True


# --- changing the option ---------------------------------------------------------------------


async def test_admin_unmarks_a_group_and_the_change_is_audited(client, as_admin, company_a, make_item_group, audit_rows):
    """Inventory 50 · case 03."""
    group = await make_item_group(name="Limpeza")

    response = await client.patch(f"{BASE}/{group.id}/cmv", json={"counts_in_cmv": False}, headers=as_admin)

    assert response.status_code == 200
    assert response.json()["data"]["counts_in_cmv"] is False
    assert await _cmv_flag(client, as_admin, group) is False
    [entry] = await _group_audits(audit_rows, company_a)
    assert entry.action == "update"
    assert entry.entity_id == group.id
    assert entry.changes == {"counts_in_cmv": {"from": True, "to": False}}

    back = await client.patch(f"{BASE}/{group.id}/cmv", json={"counts_in_cmv": True}, headers=as_admin)
    assert back.json()["data"]["counts_in_cmv"] is True
    # One test transaction: every row shares the same created_at, so compare as a set, not by order
    changes = [row.changes["counts_in_cmv"] for row in await _group_audits(audit_rows, company_a)]
    assert len(changes) == 2
    assert {"from": True, "to": False} in changes
    assert {"from": False, "to": True} in changes


async def test_same_value_changes_nothing_and_writes_no_audit(client, as_admin, company_a, make_item_group, audit_rows):
    """Inventory 50 · case 04."""
    group = await make_item_group(name="Secos")
    first = await client.patch(f"{BASE}/{group.id}/cmv", json={"counts_in_cmv": False}, headers=as_admin)

    again = await client.patch(f"{BASE}/{group.id}/cmv", json={"counts_in_cmv": False}, headers=as_admin)
    marked_already = await client.patch(
        f"{BASE}/{(await make_item_group(name='Bebidas')).id}/cmv", json={"counts_in_cmv": True}, headers=as_admin
    )

    assert again.status_code == marked_already.status_code == 200
    assert again.json()["data"]["updated_at"] == first.json()["data"]["updated_at"]
    assert len(await _group_audits(audit_rows, company_a)) == 1


async def test_system_group_accepts_the_option_but_stays_locked_for_the_rest(
    client, as_admin, company_a, make_item_group, audit_rows
):
    """Inventory 50 · case 05 (D2)."""
    system = await make_item_group(name="Produção", is_system=True)

    response = await client.patch(f"{BASE}/{system.id}/cmv", json={"counts_in_cmv": False}, headers=as_admin)
    rename = await client.patch(f"{BASE}/{system.id}", json={"name": "Outro"}, headers=as_admin)
    delete = await client.delete(f"{BASE}/{system.id}", headers=as_admin)

    assert response.status_code == 200
    assert response.json()["data"]["counts_in_cmv"] is False
    assert rename.status_code == delete.status_code == 409
    assert error(rename)["code"] == error(delete)["code"] == "GROUP_SYSTEM_LOCKED"
    [entry] = await _group_audits(audit_rows, company_a)
    assert entry.changes == {"counts_in_cmv": {"from": True, "to": False}}


@pytest.mark.parametrize("role", ["stockist", "cook"])
async def test_option_change_is_refused_for_stockist_and_cook(
    client, headers_of, db_session, make_item_group, company_a, audit_rows, role
):
    """Inventory 50 · case 06."""
    group = await make_item_group(name="Secos")

    response = await client.patch(f"{BASE}/{group.id}/cmv", json={"counts_in_cmv": False}, headers=headers_of[role])

    assert response.status_code == 403
    assert error(response)["code"] == "FORBIDDEN_ROLE"
    await db_session.refresh(group)
    assert group.counts_in_cmv is True
    assert await audit_rows(company_a) == []


async def test_option_change_does_not_reach_a_group_of_another_company(
    client, as_admin, db_session, make_item_group, company_b
):
    """Inventory 50 · case 07 (tenant isolation)."""
    other = await make_item_group(company_b, name="Secos")

    response = await client.patch(f"{BASE}/{other.id}/cmv", json={"counts_in_cmv": False}, headers=as_admin)

    assert response.status_code == 404
    assert error(response)["code"] == "GROUP_NOT_FOUND"
    await db_session.refresh(other)
    assert other.counts_in_cmv is True


@pytest.mark.parametrize("body", [{}, {"counts_in_cmv": None}, {"counts_in_cmv": "sim"}, {"counts_in_cmv": 1},
                                  {"counts_in_cmv": False, "name": "x"}])  # fmt: skip
async def test_option_change_rejects_an_invalid_body(client, as_admin, db_session, make_item_group, body):
    """Inventory 50 · case 08."""
    group = await make_item_group(name="Secos")

    response = await client.patch(f"{BASE}/{group.id}/cmv", json=body, headers=as_admin)

    assert response.status_code == 422
    assert error(response)["code"] == "VALIDATION_ERROR"
    await db_session.refresh(group)
    assert group.counts_in_cmv is True


async def test_rename_keeps_the_option(client, as_admin, make_item_group):
    """Inventory 50 · case 09."""
    group = await make_item_group(name="Secos")
    await client.patch(f"{BASE}/{group.id}/cmv", json={"counts_in_cmv": False}, headers=as_admin)

    renamed = await client.patch(f"{BASE}/{group.id}", json={"name": "Mercearia seca"}, headers=as_admin)

    assert renamed.status_code == 200
    assert renamed.json()["data"]["counts_in_cmv"] is False


# --- list ------------------------------------------------------------------------------------


async def test_list_filters_by_the_option(client, as_admin, make_item_group):
    """Inventory 50 · cases 10 and 11."""
    await make_item_group(name="Secos")
    await make_item_group(name="Bebidas")
    off = await make_item_group(name="Limpeza")
    await client.patch(f"{BASE}/{off.id}/cmv", json={"counts_in_cmv": False}, headers=as_admin)

    def names(response) -> list[str]:
        return [row["name"] for row in response.json()["data"]]

    marked = await client.get(BASE, params={"counts_in_cmv": "true"}, headers=as_admin)
    unmarked = await client.get(BASE, params={"counts_in_cmv": "false"}, headers=as_admin)
    everything = await client.get(BASE, headers=as_admin)

    assert names(marked) == ["Bebidas", "Secos"]
    assert marked.json()["meta"]["total_items"] == 2
    assert names(unmarked) == ["Limpeza"]
    assert unmarked.json()["meta"]["total_items"] == 1
    assert names(everything) == ["Bebidas", "Limpeza", "Secos"]
    assert everything.json()["meta"]["total_items"] == 3
    assert {row["name"]: row["counts_in_cmv"] for row in everything.json()["data"]} == {
        "Bebidas": True,
        "Limpeza": False,
        "Secos": True,
    }


# --- reads of the stock count ----------------------------------------------------------------


async def test_cmv_countable_items_follow_the_option_and_the_balance(
    db_session, count_ctx, make_item_group, make_item, make_category, add_balance
):
    """Inventory 50 · case 12."""
    secos = await make_item_group(name="Secos")
    limpeza = await make_item_group(name="Limpeza")
    limpeza.counts_in_cmv = False
    await db_session.flush()
    grains = await make_category(name="Grãos")
    cleaning = await make_category(name="Produtos de limpeza")
    active_marked = await make_item(name="Arroz", group=secos, category=grains)
    await make_item(name="Detergente", group=limpeza, category=cleaning)
    inactive_with_balance = await make_item(name="Feijão", group=secos, category=grains, is_active=False)
    await add_balance(inactive_with_balance, 2000)
    await make_item(name="Lentilha", group=secos, category=grains, is_active=False)  # no balance
    unmarked_with_balance = await make_item(name="Sabão", group=limpeza, category=cleaning, is_active=False)
    await add_balance(unmarked_with_balance, 500)

    ids = await list_cmv_countable_item_ids(db_session, count_ctx, limit=100)

    assert ids == [active_marked.id, inactive_with_balance.id]  # category "Grãos", then name
    assert await list_cmv_countable_item_ids(db_session, count_ctx, limit=1) == [active_marked.id]


async def test_has_cmv_group_follows_the_option(db_session, count_ctx, make_item_group):
    """Inventory 50 · case 13."""
    assert await has_cmv_group(db_session, count_ctx) is False  # no group at all
    first = await make_item_group(name="Secos")
    second = await make_item_group(name="Bebidas")
    first.counts_in_cmv = second.counts_in_cmv = False
    await db_session.flush()

    assert await has_cmv_group(db_session, count_ctx) is False

    second.counts_in_cmv = True
    await db_session.flush()

    assert await has_cmv_group(db_session, count_ctx) is True


async def test_cmv_reads_ignore_the_other_company(
    db_session, count_ctx, make_item_group, make_item, company_b, group_a, group_b
):
    """Inventory 50 · case 14 (tenant isolation)."""
    group_a.counts_in_cmv = False  # the fixture group of company A: only company B has a marked group
    await db_session.flush()
    other_group = await make_item_group(company_b, name="Secos B")
    await make_item(company_b, group=other_group, name="Arroz B")
    await make_item(company_b, name="Feijão B")  # group_b, marked too

    assert await list_cmv_countable_item_ids(db_session, count_ctx, limit=100) == []
    assert await has_cmv_group(db_session, count_ctx) is False
