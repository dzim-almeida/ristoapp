"""`GET /dashboard/financial`: the top cards, the CMV card and the losses card, all of closed cycles
(Dashboard 02 §6). The reads run in sequence on one session and nothing commits."""

import uuid
from decimal import Decimal

from sqlalchemy.ext.asyncio import AsyncSession

from src.modules.auth.public import SecurityContext
from src.modules.dashboard.schemas.financial import (
    CmvBlock,
    CmvCalculation,
    FinancialOut,
    FinancialQuery,
    LossCategoryOut,
    LossesBlock,
    LossesTopCard,
    OpenClosing,
    TopCard,
    TopCards,
)
from src.modules.dashboard.services.cycles import SelectedCycle, cycle_ref, pick_cycle
from src.modules.dashboard.services.reads import load_cycles
from src.modules.dashboard.services.variation import compare, compare_losses, revision_note
from src.modules.inventory.public import LossTotals, get_loss_totals
from src.modules.stock_count.public import ClosingRef, CycleSummary


def _card(current: Decimal, previous: Decimal | None, picked: SelectedCycle) -> TopCard:
    variation, reason = compare(current, previous, picked.no_previous)
    return TopCard(value=current, variation=variation, no_comparison=reason)


def _open_closing(closing: ClosingRef | None) -> OpenClosing | None:
    """The newest validated closing, when it is incomplete and not reversed (frame S3)."""
    if closing is None or closing.complete or closing.reversed:
        return None
    return OpenClosing(execution_id=closing.execution_id, missing_items=closing.missing_items)


class _Losses:
    """The loss totals of each distinct cycle, read once (D5)."""

    def __init__(self, session: AsyncSession, ctx: SecurityContext) -> None:
        self._session, self._ctx = session, ctx
        self._cache: dict[uuid.UUID, LossTotals] = {}

    async def of(self, summary: CycleSummary) -> LossTotals:
        key = summary.cycle.end.execution.id
        if key not in self._cache:
            cycle = summary.cycle
            self._cache[key] = await get_loss_totals(
                self._session, self._ctx, after=cycle.start.cut_at, until=cycle.end.cut_at
            )
        return self._cache[key]


async def get_financial(session: AsyncSession, ctx: SecurityContext, query: FinancialQuery) -> FinancialOut:
    loaded = await load_cycles(session, ctx)
    incomplete = _open_closing(loaded.latest_closing)
    cmv_pick = pick_cycle(loaded.summaries, query.cmv_cycle, field="cmv_cycle")  # 404 when asked for and not found
    losses_pick = pick_cycle(loaded.summaries, query.losses_cycle, field="losses_cycle")
    last = pick_cycle(loaded.summaries, None)
    if last is None or cmv_pick is None or losses_pick is None:
        return FinancialOut(generated_at=loaded.now, state="no_cycle", top=None, cmv=None, losses=None, incomplete_closing=incomplete)
    losses = _Losses(session, ctx)

    cycle, previous = last.summary, last.previous
    last_losses = await losses.of(cycle)
    previous_losses = await losses.of(previous) if previous is not None else None
    loss_variation, loss_reason = compare_losses(
        last_losses.total_value,
        previous_losses.total_value if previous_losses else None,
        without_value=last_losses.without_value_count,
        previous_without_value=previous_losses.without_value_count if previous_losses else None,
        no_previous=last.no_previous,
    )
    top = TopCards(
        cycle=cycle_ref(cycle),
        cmv=_card(cycle.cycle.total, previous.cycle.total if previous else None, last),
        stock_end=_card(cycle.cycle.closing_value, previous.cycle.closing_value if previous else None, last),
        purchases=_card(cycle.purchases_value, previous.purchases_value if previous else None, last),
        losses=LossesTopCard(
            value=last_losses.total_value, variation=loss_variation, no_comparison=loss_reason,
            without_value_count=last_losses.without_value_count,
        ),
    )  # fmt: skip

    shown, before = cmv_pick.summary, cmv_pick.previous
    cmv_variation, cmv_reason = compare(shown.cycle.total, before.cycle.total if before else None, cmv_pick.no_previous)
    cmv = CmvBlock(
        cycle=cycle_ref(shown), is_last_cycle=shown is cycle, value=shown.cycle.total,
        previous_value=before.cycle.total if before else None, variation=cmv_variation, no_comparison=cmv_reason,
        calculation=CmvCalculation(
            opening_value=shown.cycle.opening_value, purchases_value=shown.purchases_value,
            initial_balances_value=shown.initial_balances_value, closing_value=shown.cycle.closing_value,
        ),
        revision=revision_note(shown.cycle),
    )  # fmt: skip

    totals = await losses.of(losses_pick.summary)
    losses_block = LossesBlock(
        cycle=cycle_ref(losses_pick.summary), is_last_cycle=losses_pick.summary is cycle, total_value=totals.total_value,
        without_value_count=totals.without_value_count,
        by_category=[
            LossCategoryOut(category=row.category.value, value=row.value, lines=row.lines, without_value_count=row.without_value_count)
            for row in totals.by_category
        ],
    )  # fmt: skip
    return FinancialOut(generated_at=loaded.now, state="ready", top=top, cmv=cmv, losses=losses_block, incomplete_closing=incomplete)
