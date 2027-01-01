"""How much was lost, by cause, inside segments of dates, for the dashboard (Inventory 71). The same lines
the CMV calls losses. Reads only: no lock and no commit. Exposed by public.py."""

import uuid
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from enum import StrEnum

from sqlalchemy.ext.asyncio import AsyncSession

from src.core.context import TenantContext
from src.modules.inventory.constants import COUNT_DISCARD_EXPIRED_LABEL, EXPIRED_LOSS_REASON
from src.modules.inventory.database import repository
from src.modules.inventory.services.count_reads import checked_breaks
from src.modules.inventory.services.ledger import CAUSE_LABELS
from src.modules.inventory.services.replacement import get_item_lineage


class LossReason(StrEnum):
    """What a person may declare (LossCause) and what the ledger tells apart on its own."""

    SPOILED = "spoiled"  # Estragou
    DROPPED = "dropped"  # Queda ou quebra
    CONTAMINATION = "contamination"  # Contaminação
    PREP_ERROR = "prep_error"  # Erro de preparo
    OTHER = "other"  # Outro
    EXPIRED = "expired"  # Vencida: a lot past its date, or an expired label discarded by a count
    UNKNOWN = "unknown"  # Sem causa informada: a manual loss, with a free text


@dataclass(frozen=True, slots=True)
class LossTotal:
    segment: int  # date of the fact in (breaks[segment - 1], breaks[segment]]; 0 = up to the first break
    item_id: uuid.UUID  # the newest item of the family
    reason: LossReason
    value: Decimal  # R$ lost, positive; negative when a loss was undone in a later segment


# The cause a count writes before the text of a discarded label (post_count_discards)
_COUNT_LABELS = {label: LossReason(cause.value) for cause, label in CAUSE_LABELS.items()} | {
    COUNT_DISCARD_EXPIRED_LABEL: LossReason.EXPIRED
}


async def get_loss_totals(
    session: AsyncSession, ctx: TenantContext, *, breaks: Sequence[datetime]
) -> list[LossTotal]:
    """What was lost of each item, by segment and cause, with the segments of get_cycle_ledger_totals: the
    values add up to its waste type. The reversal of a loss counts at its own date, with the cause of the
    original. A loss with only a typed text has no cause. Two queries, whatever the items; no lock."""
    rows = await repository.loss_totals(
        session, company_id=ctx.company_id, breaks=checked_breaks(breaks), expired_reason=EXPIRED_LOSS_REASON,
        count_labels=_COUNT_LABELS, expired=LossReason.EXPIRED, unknown=LossReason.UNKNOWN,
    )  # fmt: skip
    lineage = await get_item_lineage(session, ctx)
    totals: dict[tuple[int, uuid.UUID, LossReason], Decimal] = {}
    for segment, item_id, reason, value in rows:
        key = (segment, lineage.newest(item_id), LossReason(reason))
        totals[key] = totals.get(key, Decimal(0)) + value
    return [LossTotal(segment, item_id, reason, value) for (segment, item_id, reason), value in totals.items()]
