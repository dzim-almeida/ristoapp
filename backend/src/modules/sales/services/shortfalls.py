"""Shortfalls: pending per item and their resolution (Sales 07 §6.3; decisions 6, 7, 13 and 17).

A shortfall is what a sale asked for and the stock did not have. It is resolved per item (D1),
from the oldest posting to the newest (D2), as far as the stored valid stock covers, at the
average cost of the day; the loop stops at the first incomplete coverage (D3). The ledger lines
carry the original posting's reference (D4), so the posting's reversal undoes them too.
"""

import logging
import uuid
from collections import defaultdict
from decimal import ROUND_HALF_UP, Decimal

from sqlalchemy.ext.asyncio import AsyncSession

from src.core.context import TenantContext
from src.modules.auth.public import SecurityContext
from src.modules.inventory.public import (
    SaleConsumptionLine,
    SaleConsumptionRequest,
    StockItemInfo,
    StockOrigin,
    StockReference,
    factor_to_base,
    get_stock_items,
    normalize_name,
    post_sale_consumption,
    preview_sale_consumption,
    to_display,
)
from src.modules.sales import errors
from src.modules.sales.constants import RESOLUTION_REASON, SHORTFALLS_CODES_SHOWN
from src.modules.sales.database import repository
from src.modules.sales.database.model import SalePosting, SalePostingLine, SaleShortfallResolution
from src.modules.sales.schemas.shortfalls import (
    ResolutionOut,
    ResolutionPostingOut,
    ShortfallOut,
    ShortfallPostingOut,
    ShortfallsQuery,
    ShortfallsSummaryOut,
)

logger = logging.getLogger(__name__)

_DISPLAY_COST = Decimal("0.0001")

Pending = list[tuple[SalePostingLine, SalePosting]]


def _pending_of(line: SalePostingLine) -> Decimal:
    return line.shortfall - line.resolved_quantity


def _by_item(rows: Pending) -> dict[uuid.UUID, Pending]:
    """Grouped per item, each group already oldest posting first."""
    groups: dict[uuid.UUID, Pending] = defaultdict(list)
    for line, posting in rows:
        groups[line.item_id].append((line, posting))
    return groups


def _reason(group: Pending) -> str:
    reasons = {line.shortfall_reason for line, _ in group}
    return reasons.pop() if len(reasons) == 1 else "MIXED"


async def _coverage(session: AsyncSession, ctx: TenantContext, groups: dict[uuid.UUID, Pending]) -> dict[uuid.UUID, SaleConsumptionLine]:
    """What a resolution would write off now, in one preview for every item (D6)."""
    if not groups:
        return {}
    requests = [
        SaleConsumptionRequest(item_id=item_id, quantity=sum((_pending_of(line) for line, _ in group), Decimal(0)))
        for item_id, group in groups.items()
    ]
    return {line.item_id: line for line in (await preview_sale_consumption(session, ctx, requests)).lines}


def _shortfall_out(group: Pending, info: StockItemInfo, covered: SaleConsumptionLine) -> ShortfallOut:
    unit = info.unit
    pending = sum((_pending_of(line) for line, _ in group), Decimal(0))
    return ShortfallOut(
        item_id=info.id,
        name=info.name,
        unit=unit,
        pending=to_display(pending, unit),
        reason=_reason(group),
        balance=to_display(info.balance, unit),
        coverable=to_display(covered.posted, unit),
        coverable_value=covered.total_value,
        average_cost=(covered.unit_cost * factor_to_base(unit)).quantize(_DISPLAY_COST, rounding=ROUND_HALF_UP)
        if covered.unit_cost is not None
        else None,
        postings=[
            ShortfallPostingOut(
                posting_id=posting.id,
                code=posting.code,
                period_start=posting.period_start,
                period_end=posting.period_end,
                confirmed_at=posting.confirmed_at,
                pending=to_display(_pending_of(line), unit),
                reason=line.shortfall_reason,
            )
            for line, posting in group
        ],
    )


async def list_shortfalls(session: AsyncSession, ctx: TenantContext, query: ShortfallsQuery) -> tuple[list[ShortfallOut], int]:
    """Per item, the item with the oldest pending posting first, then the name; filters before the page."""
    groups = _by_item(await repository.pending_lines(session, company_id=ctx.company_id))
    infos = await get_stock_items(session, ctx, list(groups))
    wanted = normalize_name(query.search) if query.search else None
    chosen = [
        item_id
        for item_id, group in groups.items()
        if (wanted is None or wanted in normalize_name(infos[item_id].name))
        and (query.reason is None or _reason(group) in (query.reason, "MIXED"))
    ]
    chosen.sort(key=lambda item_id: (groups[item_id][0][1].confirmed_at, str(groups[item_id][0][1].id), normalize_name(infos[item_id].name)))
    page = chosen[query.offset : query.offset + query.page_size]
    covered = await _coverage(session, ctx, {item_id: groups[item_id] for item_id in page})
    return [_shortfall_out(groups[item_id], infos[item_id], covered[item_id]) for item_id in page], len(chosen)


async def get_summary(session: AsyncSession, ctx: TenantContext) -> ShortfallsSummaryOut:
    """The cards, over every pending shortfall, without filters (Sales 07 revision 1)."""
    rows = await repository.pending_lines(session, company_id=ctx.company_id)
    groups = _by_item(rows)
    postings: list[SalePosting] = []
    for _, posting in rows:  # oldest first
        if posting.id not in {p.id for p in postings}:
            postings.append(posting)
    covered = await _coverage(session, ctx, groups)
    oldest = postings[0] if postings else None
    return ShortfallsSummaryOut(
        items=len(groups),
        postings=len(postings),
        posting_codes=[posting.code for posting in postings[:SHORTFALLS_CODES_SHOWN]],
        oldest_posting_code=oldest.code if oldest else None,
        oldest_confirmed_at=oldest.confirmed_at if oldest else None,
        resolvable_items=sum(1 for line in covered.values() if line.posted > 0),
    )


async def resolve_shortfall(session: AsyncSession, ctx: SecurityContext, item_id: uuid.UUID) -> ResolutionOut:
    """Writes off what the stock covers now, oldest posting first; may be partial (decision 17)."""
    group = await repository.lock_pending_lines(session, company_id=ctx.company_id, item_id=item_id)
    if not group:
        raise errors.shortfall_not_found()
    touched: list[tuple[SalePosting, Decimal, Decimal]] = []  # (posting, resolved, still pending), base unit
    total_value = Decimal("0.00")
    for line, posting in group:
        pending = _pending_of(line)
        result = await post_sale_consumption(
            session,
            ctx,
            StockReference(origin=StockOrigin.SALES, id=posting.id, code=posting.code),
            [SaleConsumptionRequest(item_id=item_id, quantity=pending)],
            reason=RESOLUTION_REASON.format(code=posting.code),
        )
        [written] = result.lines
        if written.posted > 0:
            line.resolved_quantity += written.posted
            total_value += written.total_value
            await repository.add_resolution(
                session,
                SaleShortfallResolution(
                    company_id=ctx.company_id,
                    created_by=ctx.user_id,
                    posting_line_id=line.id,
                    quantity=written.posted,
                    total_value=written.total_value,
                    resolved_by_name=ctx.name,
                ),
            )
            touched.append((posting, written.posted, _pending_of(line)))
        if written.posted < pending:
            break  # D3: a newer posting never goes before an older one still pending
    if not touched:
        raise errors.shortfall_not_covered()  # nothing was written (D5)
    await session.commit()
    logger.info(
        "sales_shortfall_resolved",
        extra={
            "company_id": str(ctx.company_id),
            "actor_id": str(ctx.user_id),
            "item_id": str(item_id),
            "postings": len(touched),
        },
    )
    info = (await get_stock_items(session, ctx, [item_id]))[item_id]
    unit = info.unit
    still = sum((_pending_of(line) for line, _ in group), Decimal(0))
    return ResolutionOut(
        item_id=item_id,
        name=info.name,
        unit=unit,
        resolved=to_display(sum((resolved for _, resolved, _ in touched), Decimal(0)), unit),
        total_value=total_value,
        still_pending=to_display(still, unit),
        postings=[
            ResolutionPostingOut(posting_id=posting.id, code=posting.code, resolved=to_display(resolved, unit), still_pending=to_display(rest, unit))
            for posting, resolved, rest in touched
        ],
    )
