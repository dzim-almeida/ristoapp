"""Helpers for the tests that read labels (Inventory 38 moved them out of test_label_return_api).

`legacy_return` writes what the removed return route used to write, so that the tests of the
counts can still start from the history of an old return (the lines stay in the ledger; Inventory 38 D4).
"""

import uuid
from datetime import timedelta

import pytest
from decimal import Decimal


from sqlalchemy import select

from src.modules.auth.public import CompanyRole, SecurityContext
from src.modules.inventory.database import repository
from src.modules.inventory.database.model import (
    InventoryItem,
    MovementType,
    PortionStatus,
    StockLabelReturn,
    StockLabelUse,
    StockLot,
    StockLotPortion,
    StockMovement,
    StockOrigin,
)
from src.modules.inventory.public import StockReference
from src.modules.inventory.schemas.items import Unit
from src.modules.inventory.services import ledger, lots
from src.modules.inventory.units import factor_to_base, to_display
from src.modules.inventory.valuation import round_half_up
from tests.modules.inventory.test_label_use_api import read


async def used(client, headers, lot, number: int = 1, **body) -> dict:
    response = await read(client, headers, lot, number, **body)
    assert response.status_code == 201, response.text
    return response.json()["data"]


async def expire(session, lot) -> None:
    lot.expires_at = lot.produced_at + timedelta(minutes=1)
    await session.flush()


async def legacy_return(session, use: dict, *, actor: str = "Cozinheiro A") -> StockLabelReturn:
    """The old return of a whole portion: a `label_return` line at the average cost of the moment,
    the label stored again and the history row of the return."""
    stored = await session.get(StockLabelUse, uuid.UUID(use["id"]))
    item = await session.get(InventoryItem, stored.item_id)
    lot = await session.get(StockLot, stored.lot_id)
    portion = await session.get(StockLotPortion, stored.portion_id)
    ctx = SecurityContext(user_id=stored.created_by, company_id=stored.company_id, role=CompanyRole.COOK, name=actor)
    latest = await repository.latest_line(session, company_id=stored.company_id, item_id=item.id)
    average = latest.average_cost_after
    unit = Unit(item.unit)
    movement = await ledger.append(
        session,
        ctx,
        StockMovement(
            item_id=item.id,
            movement_type=MovementType.LABEL_RETURN,
            input_quantity=to_display(stored.quantity, unit),
            input_unit=unit,
            applied_factor=factor_to_base(unit),
            quantity=stored.quantity,
            total_value=round_half_up(stored.quantity * average, 2),
            unit_cost=average,
            average_cost_after=average,
            origin=StockOrigin.PRODUCTION if stored.reference_id else None,
            reference_id=stored.reference_id,
            reference_code=stored.reference_code,
        ),
    )
    await lots.write_parts(session, ctx, movement, [(lot, stored.quantity)], portion_id=portion.id)
    portion.status = PortionStatus.STORED
    entry = StockLabelReturn(
        company_id=stored.company_id, created_by=stored.created_by, use_id=stored.id, movement_id=movement.id,
        kind="return", quantity=stored.quantity, actor_name=actor,
    )  # fmt: skip
    session.add(entry)
    await session.flush()
    return entry


@pytest.fixture
async def order(db_session, make_item, make_lot):
    """A completed order: its lot of Base, whose reference the readings carry."""
    base = await make_item(name="Base", kind="semi_prepared")
    lot = await make_lot(base, code="OP-2026-100", quantity=4000, expires_in=48)
    return {"item": base, "lot": lot, "reference": StockReference(origin=StockOrigin.PRODUCTION, id=lot.reference_id, code=lot.code)}


async def read_in_order(session, ctx, lot, number, reference) -> dict:
    """What the removed reading inside an order wrote (Production 22): a `production_use` line with the
    reference of the order and the reading with the same reference, as the old history keeps them."""
    portion = await session.scalar(select(StockLotPortion).where(StockLotPortion.lot_id == lot.id, StockLotPortion.number == number))
    item = await session.get(InventoryItem, lot.item_id)
    unit = Unit(item.unit)
    quantity = lot.balance if lot.portioning == "whole" else portion.quantity
    latest = await repository.latest_line(session, company_id=item.company_id, item_id=item.id)
    average = latest.average_cost_after
    movement = await ledger.append(
        session,
        ctx,
        StockMovement(
            item_id=item.id,
            movement_type=MovementType.PRODUCTION_USE,
            input_quantity=-to_display(quantity, unit),
            input_unit=unit,
            applied_factor=factor_to_base(unit),
            quantity=-quantity,
            total_value=-round_half_up(quantity * average, 2),
            unit_cost=average,
            average_cost_after=average,
            origin=reference.origin,
            reference_id=reference.id,
            reference_code=reference.code,
        ),
    )
    await lots.write_parts(session, ctx, movement, [(lot, -quantity)], portion_id=None if lot.portioning == "whole" else portion.id)
    portion.status = PortionStatus.USED
    entry = StockLabelUse(
        company_id=item.company_id, created_by=ctx.user_id, item_id=item.id, lot_id=lot.id, portion_id=portion.id,
        movement_id=movement.id, quantity=quantity, actor_name=ctx.name, reference_id=reference.id, reference_code=reference.code,
    )  # fmt: skip
    session.add(entry)
    await session.flush()
    return {"id": str(entry.id)}


async def legacy_pot_read(session, lot, quantity: str, *, actor: str = "Cozinheiro A") -> StockLabelUse:
    """The old partial reading of a pot (before count decision 151): `quantity` in the display unit of
    the item, the label stays in the stock. For the tests of the counts that weigh a pot."""
    portion = await session.scalar(select(StockLotPortion).where(StockLotPortion.lot_id == lot.id, StockLotPortion.number == 1))
    item = await session.get(InventoryItem, lot.item_id)
    unit = Unit(item.unit)
    quantity_base = Decimal(quantity) * factor_to_base(unit)
    ctx = SecurityContext(user_id=item.created_by, company_id=item.company_id, role=CompanyRole.COOK, name=actor)
    latest = await repository.latest_line(session, company_id=item.company_id, item_id=item.id)
    average = latest.average_cost_after
    movement = await ledger.append(
        session,
        ctx,
        StockMovement(
            item_id=item.id,
            movement_type=MovementType.LABEL_USE,
            input_quantity=-Decimal(quantity),
            input_unit=unit,
            applied_factor=factor_to_base(unit),
            quantity=-quantity_base,
            total_value=-round_half_up(quantity_base * average, 2),
            unit_cost=average,
            average_cost_after=average,
        ),
    )
    await lots.write_parts(session, ctx, movement, [(lot, -quantity_base)])
    entry = StockLabelUse(
        company_id=item.company_id, created_by=item.created_by, item_id=item.id, lot_id=lot.id, portion_id=portion.id,
        movement_id=movement.id, quantity=quantity_base, actor_name=actor,
    )  # fmt: skip
    session.add(entry)
    await session.flush()
    return entry
