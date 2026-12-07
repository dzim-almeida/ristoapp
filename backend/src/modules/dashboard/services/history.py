"""`GET /dashboard/count-history`: the CMV of each of the last closed cycles (Dashboard 13 §6). It costs the
two reads of `load_cycles` and nothing else; nothing commits."""

from sqlalchemy.ext.asyncio import AsyncSession

from src.modules.auth.public import SecurityContext
from src.modules.dashboard.constants import SELECTOR_CYCLES
from src.modules.dashboard.schemas.history import CountHistoryOut, HistoryCycle
from src.modules.dashboard.services.cycles import cycle_ref, pick_cycle
from src.modules.dashboard.services.reads import load_cycles
from src.modules.dashboard.services.variation import compare, revision_note


async def get_count_history(session: AsyncSession, ctx: SecurityContext) -> CountHistoryOut:
    loaded = await load_cycles(session, ctx)
    cycles = []
    for index, summary in enumerate(loaded.summaries[:SELECTOR_CYCLES]):
        picked = pick_cycle(loaded.summaries, summary.cycle.end.execution.id)  # the neighbour, without a query
        variation, reason = compare(
            summary.cycle.total, picked.previous.cycle.total if picked.previous else None, picked.no_previous
        )
        cycles.append(
            HistoryCycle(
                cycle=cycle_ref(summary), value=summary.cycle.total, is_last_cycle=index == 0,
                variation=variation, no_comparison=reason, revision=revision_note(summary.cycle),
            )  # fmt: skip
        )
    return CountHistoryOut(generated_at=loaded.now, cycles=cycles[::-1])
