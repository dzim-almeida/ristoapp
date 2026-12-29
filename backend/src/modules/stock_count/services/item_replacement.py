"""The stock count when the unit of an item changes (Stock-Count 44): the groups and what is not measured
yet in an open count follow to the new item. What was measured or validated stays with the old one.

Reached only through `register_replacement_handler` (main.py): the inventory never imports this module."""

import hashlib
import json
import uuid
from datetime import UTC, datetime

from sqlalchemy.ext.asyncio import AsyncSession

from src.modules.auth.public import SecurityContext
from src.modules.inventory.public import (
    NewItem,
    ReplacedItem,
    ReplacementBlock,
    ReplacementChoices,
    ReplacementPlan,
    UnitConversion,
    get_stock_markers,
)
from src.modules.stock_count.constants import format_code
from src.modules.stock_count.database import repository
from src.modules.stock_count.database.model import RoundStatus
from src.modules.stock_count.services.closings import accepts_late_count
from src.modules.stock_count.services.executions import WORKING_STATUSES


def _measured_in(code: str) -> ReplacementBlock:
    return ReplacementBlock(
        code="ITEM_IN_OPEN_COUNT",
        message=f"Este insumo já foi medido na contagem {code}. Valide ou cancele a contagem antes de trocar a unidade.",
    )


def _missing_in(code: str) -> ReplacementBlock:
    return ReplacementBlock(
        code="ITEM_MISSING_IN_CLOSING",
        message=f"Este insumo ficou sem medição no fechamento {code}. Faça a contagem atrasada antes de trocar a unidade.",
    )


class StockCountReplacement:
    name = "stock_count"

    async def _blocks(self, session: AsyncSession, ctx: SecurityContext, item_id: uuid.UUID) -> list[ReplacementBlock]:
        measured = await repository.open_counts_that_measured(
            session, company_id=ctx.company_id, item_id=item_id, statuses=WORKING_STATUSES
        )
        blocks = [_measured_in(format_code(number)) for number in measured]
        for closing in await repository.closings_missing_item(session, company_id=ctx.company_id, item_id=item_id):
            # A closing that no longer accepts a late count stays incomplete with or without the change
            if await accepts_late_count(session, ctx, closing):
                blocks.append(_missing_in(format_code(closing.code_number)))
        return blocks

    async def plan(
        self, session: AsyncSession, ctx: SecurityContext, item: ReplacedItem, conversion: UnitConversion
    ) -> ReplacementPlan:
        groups = await repository.group_links_of_item(session, company_id=ctx.company_id, item_id=item.id)
        counts = await repository.open_count_items_of(
            session, company_id=ctx.company_id, item_id=item.id, statuses=WORKING_STATUSES
        )
        parts = [
            [[str(group.id), link.position] for link, group in groups],
            [[str(row.id), row.status, row.version] for row in counts],
        ]
        return ReplacementPlan(
            blocks=tuple(await self._blocks(session, ctx, item.id)),
            moved={"count_groups": len(groups), "open_counts": len(counts)},
            fingerprint=hashlib.sha256(json.dumps(parts).encode()).hexdigest(),
        )

    async def apply(
        self,
        session: AsyncSession,
        ctx: SecurityContext,
        item: ReplacedItem,
        new_item: NewItem,
        conversion: UnitConversion,
        choices: ReplacementChoices,
    ) -> None:
        """The caller has checked the plan again under the lock of the references: nothing here is measured."""
        now = datetime.now(UTC)
        for link, group in await repository.group_links_of_item(
            session, company_id=ctx.company_id, item_id=item.id, lock=True
        ):
            link.item_id = new_item.id
            group.updated_at = now
        rows = await repository.open_count_items_of(
            session, company_id=ctx.company_id, item_id=item.id, statuses=WORKING_STATUSES, lock=True
        )
        for row in rows:
            row.item_id, row.item_name, row.item_sku = new_item.id, new_item.name, new_item.sku
            row.unit, row.base_unit = new_item.unit.value, new_item.base_unit.value
            row.version += 1  # whoever has the item open is told that it changed
        await session.flush()
        if not rows:
            return
        marker = (await get_stock_markers(session, ctx, [new_item.id])).get(new_item.id)
        rounds = await repository.live_rounds(
            session, company_id=ctx.company_id, count_item_ids=[row.id for row in rows], for_update=True
        )
        for round_ in rounds.values():
            if round_.status == RoundStatus.OPEN.value and marker is not None:
                round_.reference_balance, round_.reference_average_cost = marker.balance, marker.average_cost
                round_.ledger_marker_start, round_.reference_taken_at = marker.entry_number, now
        await session.flush()


stock_count_replacement = StockCountReplacement()
