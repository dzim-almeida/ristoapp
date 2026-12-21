"""Fixtures of the stock count module tests (Stock-Count 01 §6.8).

Companies, roles, headers and items come from the inventory tests (imported by name, which
registers them in this folder too).
"""

import uuid
from datetime import UTC, date, datetime, time
from decimal import Decimal

import pytest
from sqlalchemy import delete, select, update

from src.modules.inventory.database.model import InventoryItem
from src.modules.inventory.public import normalize_name
from src.modules.stock_count.constants import DEFAULT_TIMEZONE
from src.modules.stock_count.database.repository import next_code_number
from src.modules.stock_count.services.recurrence import local_today
from src.modules.stock_count.database.model import (
    StockCountClosingItem,
    StockCountCounter,
    StockCountEvent,
    StockCountExecution,
    StockCountExecutionGroup,
    StockCountExecutionGroupItem,
    StockCountGroup,
    StockCountGroupItem,
    StockCountItem,
    StockCountLabel,
    StockCountMeasurement,
    StockCountRoutine,
    StockCountRoutineGroup,
    StockCountRound,
)

# Fixtures of the inventory tests reused here
from tests.modules.inventory.conftest import (  # noqa: F401
    add_balance,
    add_movement,
    admin_a,
    admin_b,
    as_admin,
    as_admin_b,
    as_cook,
    as_stockist,
    category_a,
    committed_company,
    company_a,
    company_b,
    cook_a,
    count_ctx,
    error,
    headers_of,
    make_category,
    make_conservation_mode,
    group_a,
    group_b,
    link_group_category,
    make_item_group,
    make_item,
    make_lot,
    make_package,
    stockist_a,
    with_cost,
)

STOCK_COUNT_URL = "/api/v1/stock-count"


def today() -> date:
    return local_today(DEFAULT_TIMEZONE)


def completed(user) -> dict:
    """Columns of a completed execution validated by the user (a (user, member) pair)."""
    now = datetime.now(UTC)
    return {
        "status": "completed", "submitted_at": now, "validated_at": now,
        "validated_by": user[0].id, "validated_by_name": user[0].name,
    }  # fmt: skip


def cancelled(user, *, started: bool = True) -> dict:
    now = datetime.now(UTC)
    return {
        "status": "cancelled", "cancelled_at": now, "cancelled_by": user[0].id, "cancelled_by_name": user[0].name,
        "cancel_reason": "Motivo do cancelamento", "started_at": now if started else None,
    }  # fmt: skip


async def committed_item(company_data, name: str, **columns) -> InventoryItem:
    """An active item committed in the company of committed_stock_count_company (concurrency
    tests); base g shown in kg."""
    async with company_data["factory"]() as session:
        values = {
            "company_id": company_data["company"].id,
            "created_by": company_data["admin_id"],
            "category_id": company_data["category"].id,
            "group_id": company_data["group"].id,
            "name": name,
            "normalized_name": normalize_name(name),
            "base_unit": "g",
            "unit": "kg",
            "min_stock": Decimal(0),
            "max_stock": Decimal(1000),
        }
        item = InventoryItem(**(values | columns))
        session.add(item)
        await session.commit()
        return item


async def purge_stock_count(session, company_id) -> None:
    """Remove the stock count data of a company committed by a test, before the inventory's
    purge_company (the module holds RESTRICT foreign keys to items, packages and users)."""
    executions = select(StockCountExecution.id).where(StockCountExecution.company_id == company_id)
    await session.execute(delete(StockCountClosingItem).where(StockCountClosingItem.company_id == company_id))
    await session.execute(delete(StockCountEvent).where(StockCountEvent.company_id == company_id))
    await session.execute(delete(StockCountLabel).where(StockCountLabel.company_id == company_id))
    await session.execute(delete(StockCountMeasurement).where(StockCountMeasurement.company_id == company_id))
    await session.execute(delete(StockCountRound).where(StockCountRound.company_id == company_id))
    await session.execute(
        delete(StockCountExecutionGroupItem).where(StockCountExecutionGroupItem.company_id == company_id)
    )
    await session.execute(delete(StockCountItem).where(StockCountItem.company_id == company_id))
    await session.execute(delete(StockCountExecutionGroup).where(StockCountExecutionGroup.company_id == company_id))
    # Corrections point to their originals (RESTRICT): unlink before deleting
    await session.execute(
        update(StockCountExecution)
        .where(StockCountExecution.id.in_(executions))
        .values(corrects_execution_id=None, closing_execution_id=None)
    )
    await session.execute(delete(StockCountExecution).where(StockCountExecution.company_id == company_id))
    await session.execute(delete(StockCountRoutineGroup).where(StockCountRoutineGroup.company_id == company_id))
    await session.execute(delete(StockCountRoutine).where(StockCountRoutine.company_id == company_id))
    await session.execute(delete(StockCountGroupItem).where(StockCountGroupItem.company_id == company_id))
    await session.execute(delete(StockCountGroup).where(StockCountGroup.company_id == company_id))
    await session.execute(delete(StockCountCounter).where(StockCountCounter.company_id == company_id))


@pytest.fixture
async def committed_stock_count_company(committed_company):
    """The inventory's committed_company, with the stock count data removed before its own
    cleanup."""
    yield committed_company
    async with committed_company["factory"]() as session:
        await purge_stock_count(session, committed_company["company"].id)
        await session.commit()


@pytest.fixture
def make_group(db_session, company_a, admin_a, make_item):
    """Insert a group (company A, active, with one item unless items are given)."""
    names: dict = {}

    async def factory(name: str | None = None, *, items=None, company=None, created_by=None, **columns):
        company = company or company_a
        names[company.id] = names.get(company.id, 0) + 1
        name = name or f"Grupo {names[company.id]}"
        if items is None:
            items = [await make_item(name=f"Insumo do grupo {names[company.id]}", company=company)] if company == company_a else []
        group = StockCountGroup(
            company_id=company.id,
            created_by=created_by or admin_a[0].id,
            name=name,
            normalized_name=normalize_name(name),
            last_changed_by_name="Admin A",
            **columns,
        )
        db_session.add(group)
        await db_session.flush()
        for position, item in enumerate(items):
            db_session.add(
                StockCountGroupItem(company_id=company.id, group_id=group.id, item_id=item.id, position=position)
            )
        await db_session.flush()
        return group

    return factory


@pytest.fixture
def make_routine(db_session, company_a, admin_a):
    """Insert a routine (company A, daily, active, starting today, responsible admin A unless
    another (user, member) pair is given)."""
    names: dict = {}

    async def factory(name: str | None = None, *, groups=(), responsible=None, company=None, **columns):
        company = company or company_a
        names[company.id] = names.get(company.id, 0) + 1
        name = name or f"Rotina {names[company.id]}"
        responsible = responsible or admin_a
        values = {
            "company_id": company.id,
            "created_by": admin_a[0].id,
            "name": name,
            "normalized_name": normalize_name(name),
            "default_responsible_id": responsible[0].id,
            "default_responsible_name": responsible[0].name,
            "modality": "blind",
            "frequency": "daily",
            "starts_on": local_today(DEFAULT_TIMEZONE),
            "scheduled_time": time(8, 0),
            "status": "active",
            "last_changed_by_name": "Admin A",
        }
        routine = StockCountRoutine(**(values | columns))
        db_session.add(routine)
        await db_session.flush()
        for position, group in enumerate(groups):
            db_session.add(
                StockCountRoutineGroup(company_id=company.id, routine_id=routine.id, group_id=group.id, position=position)
            )
        await db_session.flush()
        return routine

    return factory


@pytest.fixture
def make_execution(db_session, company_a, admin_a):
    """Insert an execution (company A, ad hoc, in progress, responsible admin A); columns given
    override the defaults. Code numbers come from the module's counter, as the API takes them."""

    async def factory(company=None, *, routine=None, scheduled_for: date | None = None, **columns):
        company = company or company_a
        values = {
            "company_id": company.id,
            "created_by": admin_a[0].id,
            "code_number": await next_code_number(db_session, company_id=company.id),
            "scope": "items",
            "timezone": "America/Sao_Paulo",
            "modality": "blind",
            "status": "in_progress",
            "responsible_id": admin_a[0].id,
            "responsible_name": "Admin A",
            "created_by_name": "Admin A",
            "started_at": datetime.now(UTC),
        }
        if routine is None and scheduled_for is not None:
            values["scheduled_for"] = scheduled_for
        if routine is not None:
            values |= {
                "scope": "routine",
                "routine_id": routine.id,
                "routine_name": routine.name,
                "scheduled_for": scheduled_for or local_today(DEFAULT_TIMEZONE),
            }
        execution = StockCountExecution(**(values | columns))
        db_session.add(execution)
        await db_session.flush()
        return execution

    return factory


@pytest.fixture
def card_of(db_session):
    """Write the responsible of a card (frozen group) straight into the database (Stock-Count 50 §10): the
    card is found by its name; the responsible is a (user, member) pair. Returns the card id."""

    async def factory(execution: dict, name: str, user) -> str:
        card = await db_session.scalar(
            select(StockCountExecutionGroup).where(
                StockCountExecutionGroup.execution_id == uuid.UUID(str(execution["id"])),
                StockCountExecutionGroup.group_name == name,
            )
        )
        assert card is not None, name
        card.responsible_id = user[0].id
        card.responsible_name = user[0].name
        await db_session.flush()
        return str(card.id)

    return factory


async def start_count(client, headers, items, **body) -> tuple[dict, list[dict]]:
    """An ad hoc execution of the items, started through the API; returns it and its items in
    order (Stock-Count 05)."""
    payload = {"name": "Contagem de teste", "scope": "items", "item_ids": [str(item.id) for item in items], "start": True, **body}
    response = await client.post(f"{STOCK_COUNT_URL}/executions", json=payload, headers=headers)
    assert response.status_code == 201, response.text
    execution = response.json()["data"]
    listed = await client.get(
        f"{STOCK_COUNT_URL}/executions/{execution['id']}/items", params={"page_size": 100}, headers=headers
    )
    assert listed.status_code == 200, listed.text
    return execution, listed.json()["data"]


async def start_count_without_cards(client, headers, items, db_session, **body) -> tuple[dict, list[dict]]:
    """A count as the ones of before the remodeling were, with no card: it opens as any other and its cards are
    deleted straight in the database (Stock-Count 52: a count without a card only exists in the history)."""
    execution, rows = await start_count(client, headers, items, **body)
    await db_session.execute(
        delete(StockCountExecutionGroup).where(StockCountExecutionGroup.execution_id == uuid.UUID(execution["id"]))
    )
    await db_session.flush()
    return execution, rows


async def send_cards(client, headers, execution: dict):
    """Send every card still open, as the admin does in the cards' place (Stock-Count 50): the finalization of
    the count needs all of them (Stock-Count 51). Returns the first refusal (a card with a pending item), or None."""
    detail = await client.get(f"{STOCK_COUNT_URL}/executions/{execution['id']}", headers=headers)
    for card in detail.json()["data"].get("groups", []):
        if card["submitted_at"] is None:
            sent = await client.post(
                f"{STOCK_COUNT_URL}/executions/{execution['id']}/cards/{card['id']}/submit", headers=headers
            )
            if sent.status_code != 200:
                return sent
    return None


async def submit_count(client, headers, execution: dict):
    """The finalization of the admin after sending the cards that are left; returns the response (the refusal of
    a card, such as ITEMS_PENDING, when one of them cannot be sent)."""
    refused = await send_cards(client, headers, execution)
    if refused is not None:
        return refused
    return await client.post(f"{STOCK_COUNT_URL}/executions/{execution['id']}/submit", headers=headers)


def unit(quantity: str, unit_code: str) -> dict:
    return {"quantity": quantity, "unit": unit_code}


def package(quantity: str, package_id) -> dict:
    return {"quantity": quantity, "package_id": str(package_id)}


async def save_parts(client, headers, execution: dict, item: dict, *parts) -> dict:
    response = await client.patch(
        f"{STOCK_COUNT_URL}/executions/{execution['id']}/items/{item['id']}",
        json={"version": item["version"], "measurements": list(parts)},
        headers=headers,
    )
    assert response.status_code == 200, response.text
    return response.json()["data"]


async def counted(client, headers, plan, **body) -> tuple[dict, list[dict]]:
    """Start a count of the items of `plan` [(item, [parts])], measure and submit it (Stock-Count 06)."""
    execution, items = await start_count(client, headers, [item for item, _ in plan], **body)
    for row, (_, parts) in zip(items, plan, strict=True):
        await save_parts(client, headers, execution, row, *parts)
    submitted = await submit_count(client, headers, execution)
    assert submitted.status_code == 200, submitted.text
    return execution, items
