"""Pendencies, validate and write off, and the correction of a count (Stock-Count 06 §6.4 and §6.5;
Stock-Count 16 §6.7).

Validating writes the ledger, all or nothing (write-off decision 52), and completes the count, which
becomes immutable (decision 7).
"""

import logging
import uuid
from datetime import UTC, datetime
from decimal import Decimal

from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from src.modules.auth.public import SecurityContext, verify_user_password
from src.modules.inventory.public import (
    CountBalanceNegativeError,
    CountDiscard,
    CountSurplusWithoutCostError,
    LabelExitKind,
    StockOrigin,
    StockReference,
    Unit,
    get_item_lineage,
    get_label_exits,
    hold_item_references,
    lock_stock_items,
    post_count_discards,
    post_stock_count,
    reverse_label_reading,
    to_display,
)
from src.modules.stock_count import errors
from src.modules.stock_count.constants import format_code
from src.modules.stock_count.database import repository
from src.modules.stock_count.database.model import (
    EXECUTION_CORRECTION_INDEX,
    EventType,
    ExecutionKind,
    ExecutionStatus,
    ItemStatus,
    LabelOutcome,
    StockCountExecution,
    SurplusStatus,
)
from src.modules.stock_count.schemas.common import CodeRefOut
from src.modules.stock_count.schemas.executions import CreateExecutionRequest, ExecutionOut
from src.modules.stock_count.schemas.results import (
    CorrectionRequest,
    FoundLabelIn,
    IrregularPotIn,
    PendingsOut,
    PendingsPreviewOut,
    PendingsPreviewRequest,
    ValidateRequest,
)
from src.modules.stock_count.services import closings, composition, movement_check, write_off
from src.modules.stock_count.services.events import record_event
from src.modules.stock_count.services.executions import create_ad_hoc, execution_out, get_or_404
from src.modules.stock_count.services.reversal import require_same_unit

logger = logging.getLogger(__name__)


def _log(event: str, ctx: SecurityContext, **extra: object) -> None:
    logger.info(event, extra={"company_id": str(ctx.company_id), "actor_id": str(ctx.user_id), **extra})


async def _plan(session: AsyncSession, ctx: SecurityContext, execution: StockCountExecution, *, lock: bool):
    items = await repository.items_of_execution(session, company_id=ctx.company_id, execution_id=execution.id)
    counted = [item for item in items if item.status != ItemStatus.EXCLUDED.value]
    if not counted:
        raise errors.all_items_excluded()
    pending = [item.item_name for item in counted if item.status == ItemStatus.PENDING.value]
    if pending:
        raise errors.items_pending(pending)
    rounds = await repository.live_rounds(
        session, company_id=ctx.company_id, count_item_ids=[item.id for item in counted], for_update=lock
    )
    if lock:  # the situation read below holds until the commit (write-off decision 52)
        await lock_stock_items(session, ctx, [item.item_id for item in counted])
    required = set(await composition.cmv_item_ids(session, ctx))  # read once: the plan and the closing share it
    return counted, rounds, await write_off.plan(session, ctx, execution, items, counted, rounds, required)


async def get_pendings(session: AsyncSession, ctx: SecurityContext, execution_id: uuid.UUID) -> PendingsOut:
    """What stops the validation now, and what the admin should read before it (decision 113)."""
    execution = await get_or_404(session, ctx, execution_id)
    if execution.status != ExecutionStatus.AWAITING_VALIDATION.value:
        raise errors.execution_status_invalid(execution.status)
    _, _, plan = await _plan(session, ctx, execution, lock=False)
    return await _pendings_out(session, ctx, execution, plan)


async def preview_pendings(
    session: AsyncSession, ctx: SecurityContext, execution_id: uuid.UUID, body: PendingsPreviewRequest
) -> PendingsPreviewOut:
    """`get_pendings` as if the discards of the draft were in the validation (D4). The choice lives only in the
    body of the validation, so this is what lets the screen show it before then. Writes nothing."""
    execution = await get_or_404(session, ctx, execution_id)
    if execution.status != ExecutionStatus.AWAITING_VALIDATION.value:
        raise errors.execution_status_invalid(execution.status)
    _, _, plan = await _plan(session, ctx, execution, lock=False)
    _apply_discards(plan, [discard.portion_id for discard in body.discards])
    pendings = await _pendings_out(session, ctx, execution, plan)
    return PendingsPreviewOut(**pendings.model_dump(), discarded_labels=plan.discarded_labels())


async def _pendings_out(
    session: AsyncSession, ctx: SecurityContext, execution: StockCountExecution, plan: write_off.WriteOffPlan
) -> PendingsOut:
    closing = (await repository.closing_refs(session, company_id=ctx.company_id, executions=[execution])).get(execution.id)
    return PendingsOut(
        cut_at=execution.cut, required=plan.pendings(), unread_labels=plan.unread_labels(), warnings=plan.warnings,
        completeness=plan.completeness.value, missing_items=plan.missing_items,
        missing_at_closing=plan.missing_at_closing, closing=CodeRefOut(id=closing[0], code=format_code(closing[1])) if closing else None,
    )  # fmt: skip


def _apply_discards(plan: write_off.WriteOffPlan, portion_ids: list[uuid.UUID]) -> None:
    """A discard is for a label or pot not found that the count would write off (D4): any other is refused."""
    if not portion_ids:
        return
    not_found = {label.row.portion_id: item_plan for item_plan in plan.items for label in item_plan.discardable()}
    if any(portion_id not in not_found for portion_id in portion_ids):
        raise errors.pending_item_invalid("discards")
    for portion_id in portion_ids:
        not_found[portion_id].discarded.add(portion_id)


def _apply_classifications(plan: write_off.WriteOffPlan, body: ValidateRequest) -> dict[uuid.UUID, IrregularPotIn]:
    """After the discards: a label or pot not found that is left without a reading must be one that needs the
    classification (Q4C); a pot accepted must be an irregular one (decision 153). Any other id is refused."""
    unread = {label.row.portion_id for item_plan in plan.items for label in item_plan.unread()}
    if any(label.portion_id not in unread for label in body.unread_labels):
        raise errors.pending_item_invalid("unread_labels")
    irregular = {pot.row.portion_id for item_plan in plan.items for pot in item_plan.irregular_pots()}
    if any(pot.portion_id not in irregular for pot in body.irregular_pots):
        raise errors.pending_item_invalid("irregular_pots")
    return {pot.portion_id: pot for pot in body.irregular_pots}


def _check_returns(plan: write_off.WriteOffPlan, found: dict[uuid.UUID, FoundLabelIn]) -> None:
    """"Return by the count" only for a label that left by a count or a discard (decisions 155 and 174)."""
    for item_plan in plan.items:
        for label in item_plan.found:
            resolution = found.get(label.row.portion_id)
            if resolution is not None and resolution.action == "return" and label.exit in (LabelExitKind.READING, LabelExitKind.LOSS):
                raise errors.found_label_reversal_required(label.exit.value)


async def _reading_reversals(
    session: AsyncSession, ctx: SecurityContext, plan: write_off.WriteOffPlan, body: ValidateRequest
) -> dict[uuid.UUID, uuid.UUID]:
    """portion id -> the reading to reverse. Only for a used label found in this count whose last exit is a
    reading (D5); any other is refused before anything is written."""
    found = set(write_off.by_label(plan.items))
    if any(portion_id not in found for portion_id in body.read_reversals):
        raise errors.pending_item_invalid("read_reversals")
    exits = await get_label_exits(session, ctx, body.read_reversals)
    if any(
        exits.get(portion_id) is None or exits[portion_id].kind is not LabelExitKind.READING
        for portion_id in body.read_reversals
    ):
        raise errors.pending_item_invalid("read_reversals")
    return {portion_id: exits[portion_id].use_id for portion_id in body.read_reversals}


def _resolutions(body: ValidateRequest, counted_ids: set[uuid.UUID], read_portions: set[uuid.UUID]):
    """Every id of the body must be of this count (D4); a pendency that went away is ignored later."""
    if any(cause.item_id not in counted_ids for cause in body.causes):
        raise errors.cause_item_invalid()
    if any(accepted.item_id not in counted_ids for accepted in body.accepted_surpluses):
        raise errors.pending_item_invalid("accepted_surpluses")
    if any(found.portion_id not in read_portions for found in body.found_labels):
        raise errors.pending_item_invalid("found_labels")
    if any(item_id not in counted_ids for item_id in body.kept_surpluses):
        raise errors.pending_item_invalid("kept_surpluses")
    accepted = {accepted.item_id: accepted.reason for accepted in body.accepted_surpluses}
    found = {found.portion_id: found for found in body.found_labels}
    return accepted, found


async def validate(session: AsyncSession, ctx: SecurityContext, execution_id: uuid.UUID, body: ValidateRequest) -> ExecutionOut:
    await hold_item_references(session, ctx)  # before any other lock (Inventory 62 §6.2)
    execution = await get_or_404(session, ctx, execution_id, for_update=True)
    if execution.status == ExecutionStatus.COMPLETED.value:
        return await execution_out(session, ctx, execution)  # a lost answer (T15)
    if execution.status != ExecutionStatus.AWAITING_VALIDATION.value:
        raise errors.execution_status_invalid(execution.status)
    items = await repository.items_of_execution(session, company_id=ctx.company_id, execution_id=execution.id)
    counted_ids = {item.id for item in items if item.status == ItemStatus.COUNTED.value}
    read = await repository.read_portions(session, company_id=ctx.company_id, execution_id=execution.id)
    accepted, found = _resolutions(body, counted_ids, read)
    kept = set(body.kept_surpluses)
    if not body.purchases_attested:
        raise errors.purchases_not_attested()
    if body.password is not None:  # once, before the locks: Argon2 is slow (D5); a wrong one writes nothing
        if not await verify_user_password(session, user_id=ctx.user_id, company_id=ctx.company_id, password=body.password):
            logger.warning(
                "stock_count_validation_password_rejected",
                extra={"company_id": str(ctx.company_id), "execution_id": str(execution.id), "actor_id": str(ctx.user_id)},
            )
            raise errors.invalid_password()
    counted, rounds, plan = await _plan(session, ctx, execution, lock=True)
    _apply_discards(plan, [discard.portion_id for discard in body.discards])
    pots = _apply_classifications(plan, body)
    _check_returns(plan, found)
    readings = await _reading_reversals(session, ctx, plan, body)
    classified = {label.portion_id for label in body.unread_labels}
    unresolved = []
    for item_plan in plan.items:
        name = item_plan.item.item_name
        if item_plan.recount is not None:
            unresolved.append(("recount", name))
        elif item_plan.surplus_above_tolerance and item_plan.item.id not in accepted and item_plan.item.id not in kept:
            unresolved.append(("surplus_above_tolerance", name))
        unresolved.extend(
            ("used_label_found", f"{name}: {f.row.label_code}")
            for f in item_plan.found
            if f.row.portion_id not in found and f.row.portion_id not in readings
        )
        unresolved.extend(
            ("pot_irregular", f"{name}: {pot.row.label_code}")
            for pot in item_plan.irregular_pots()
            if pot.row.portion_id not in pots
        )
        unresolved.extend(
            ("unread_label", f"{name}: {label.row.label_code}")
            for label in item_plan.unread()
            if label.row.portion_id not in classified
        )
    if unresolved:
        raise errors.validation_pendings(unresolved)  # nothing written
    returned = {portion_id for portion_id, resolution in found.items() if resolution.action == "return"}
    reissued = frozenset(  # an item the admin keeps writes no pot, so no new label either
        pot.row.lot_id
        for item_plan in plan.items
        if item_plan.item.id not in kept
        for pot in item_plan.irregular_pots()
        if pots[pot.row.portion_id].reissue_label
    )
    code = format_code(execution.code_number)
    cut_at = execution.cut
    if execution.kind == ExecutionKind.LATE.value:  # dated at the cut of its closing (decision 145)
        cut_at = (await closings.lock_closing_of(session, ctx, execution, counted)).cut
    try:
        async with session.begin_nested():  # all or nothing, even where the session outlives the request
            posting = await post_stock_count(
                session, ctx, StockReference(origin=StockOrigin.STOCK_COUNT, id=execution.id, code=code),
                [item_plan.line(returned, keep=item_plan.item.id in kept, reissued=reissued) for item_plan in plan.items], reason=f"Contagem {code}", cut_at=cut_at,
            )  # fmt: skip
            if body.discards:  # the same transaction: all or nothing (decision 171)
                discarded = await post_count_discards(
                    session, ctx, StockReference(origin=StockOrigin.STOCK_COUNT, id=execution.id, code=code),
                    [CountDiscard(portion_id=d.portion_id, cause=d.cause, justification=d.reason) for d in body.discards],
                    cut_at=cut_at,
                )  # fmt: skip
                posting.lines.extend(discarded.lines)
            # After the count lines: a reversal written before the plan would send the item to a recount
            # ("reversal", `_recount_reason`). Same transaction: all or nothing (D5).
            for use_id in readings.values():
                await reverse_label_reading(session, ctx, use_id, reason=f"Contagem {code}")
    except CountSurplusWithoutCostError as exc:
        raise errors.surplus_without_cost(_names(plan, exc.item_ids)) from None
    except CountBalanceNegativeError as exc:
        raise errors.count_balance_negative(_names(plan, {shortage.item_id for shortage in exc.shortages})) from None
    await closings.record_closing(session, ctx, execution, items, required=plan.required)
    if execution.kind == ExecutionKind.LATE.value:
        await closings.record_late(session, ctx, execution, counted)
    written = write_off.written_by_item(posting.lines)
    causes = {cause.item_id: cause.cause.value for cause in body.causes}
    totals = {"found_returned": 0, "found_justified": 0, "accepted_surpluses": 0}
    decisions: list[tuple[EventType, uuid.UUID, str | None, dict]] = []  # recorded before "validated" (Stock-Count 28)
    for item_plan in plan.items:
        item = item_plan.item
        item.written_quantity, item.written_value = written.get(item.item_id, (Decimal(0), Decimal("0.00")))
        item.tolerance = item_plan.tolerance
        if item_plan.surplus_above_tolerance and item.id in kept:
            pass  # "Manter o estoque atual": nothing written, no status and no reason (D3, risk 178/(a))
        elif item_plan.surplus_above_tolerance:
            item.surplus_status, item.surplus_reason = SurplusStatus.ACCEPTED.value, accepted[item.id]
            totals["accepted_surpluses"] += 1
            unit = Unit(item.unit)
            decisions.append(
                (
                    EventType.SURPLUS_ACCEPTED, item.id, accepted[item.id],
                    {
                        "difference": str(to_display(item_plan.difference, unit)),
                        "tolerance": str(to_display(item_plan.tolerance, unit)), "unit": unit.value,
                    },
                )  # fmt: skip
            )
        elif item_plan.difference > 0:
            item.surplus_status = SurplusStatus.WITHIN_TOLERANCE.value
        if item.id in causes:
            item.cause = causes[item.id]
        for label in item_plan.labels:
            if label.row.portion_id in item_plan.discarded:
                continue  # a WASTE line of its own (D4): no outcome, it is not "sem leitura"
            label.row.outcome, label.row.outcome_quantity = label.outcome.value, label.quantity
            label.row.returned_by_name = label.returned_by_name
            if label.irregular:  # a pot accepted above its balance (decision 153)
                pot = pots[label.row.portion_id]
                reissue = pot.reissue_label and item.id not in kept
                label.row.outcome_reason, label.row.label_reissued = pot.reason, reissue
                unit = Unit(item.unit)
                decisions.append(
                    (
                        EventType.POT_ACCEPTED, item.id, pot.reason,
                        {
                            "lot_code": label.row.lot_code, "label": label.row.label,
                            "weight": str(to_display(label.row.weight, unit)),
                            "balance": str(to_display(label.row.pot_reference, unit)), "unit": unit.value,
                            "reissue_label": reissue,
                        },
                    )  # fmt: skip
                )
        for found_label in item_plan.found:
            if found_label.row.portion_id in readings:
                continue  # the reading was reversed: the label is back in stock, no outcome (D5)
            resolution = found[found_label.row.portion_id]
            if resolution.action == "return":
                found_label.row.outcome, found_label.row.outcome_quantity = LabelOutcome.FOUND_RETURNED.value, found_label.quantity
                totals["found_returned"] += 1
                unit = Unit(item.unit)
                decisions.append(
                    (
                        EventType.LABEL_RETURNED, item.id, None,
                        {
                            "lot_code": found_label.row.lot_code, "label": found_label.row.label,
                            "quantity": str(to_display(found_label.quantity, unit)), "unit": unit.value,
                        },
                    )  # fmt: skip
                )
            else:
                found_label.row.outcome, found_label.row.outcome_quantity = LabelOutcome.FOUND_JUSTIFIED.value, 0
                found_label.row.outcome_reason = resolution.reason
                totals["found_justified"] += 1
    if readings:  # only when there is one: the key is part of the trail of the count
        totals["read_reversed"] = len(readings)
    checks = await movement_check.check(session, ctx, [(rounds[item.id], item.item_id) for item in counted])
    for item in counted:
        rounds[item.id].ledger_marker_end = checks[rounds[item.id].id].marker_now
    execution.completeness, execution.missing_items = plan.completeness.value, plan.missing_items
    execution.status = ExecutionStatus.COMPLETED.value
    execution.validated_at, execution.validated_by, execution.validated_by_name = datetime.now(UTC), ctx.user_id, ctx.name
    for event_type, count_item_id, reason, details in decisions:
        await record_event(
            session, ctx, execution_id=execution.id, event_type=event_type, count_item_id=count_item_id,
            reason=reason, details=details,
        )  # fmt: skip
    await record_event(
        session, ctx, execution_id=execution.id, event_type=EventType.VALIDATED,
        details={
            "items": len(counted), "lines": len(posting.lines), "purchases_attested": True,
            "completeness": plan.completeness.value, **totals,
        },
    )  # fmt: skip
    await repository.delete_review_draft(session, company_id=ctx.company_id, execution_id=execution.id)
    await session.commit()
    _log("stock_count_execution_validated", ctx, execution_id=str(execution.id), lines=len(posting.lines))
    return await execution_out(session, ctx, execution)


def _names(plan: write_off.WriteOffPlan, stock_item_ids) -> list[str]:
    ids = set(stock_item_ids)
    return [item_plan.item.item_name for item_plan in plan.items if item_plan.item.item_id in ids]


async def create_correction(
    session: AsyncSession, ctx: SecurityContext, execution_id: uuid.UUID, body: CorrectionRequest
) -> ExecutionOut:
    """A new ad hoc count linked to the original (decision 31), with its items preselected. The
    original never changes; it shows `corrected_by`."""
    await hold_item_references(session, ctx)  # before any other lock (Inventory 62 §6.2)
    original = await get_or_404(session, ctx, execution_id, for_update=True)  # one correction at a time
    if original.status != ExecutionStatus.COMPLETED.value:
        raise errors.correction_not_allowed()
    active = await repository.get_correction_of(session, company_id=ctx.company_id, execution_id=original.id)
    if active is not None:
        raise errors.already_corrected(format_code(active.code_number))
    items = [
        item
        for item in await repository.items_of_execution(session, company_id=ctx.company_id, execution_id=original.id)
        if item.status != ItemStatus.EXCLUDED.value
    ]
    require_same_unit([item for item in items if item.status == ItemStatus.COUNTED.value], await get_item_lineage(session, ctx))
    by_id = {item.id: item for item in items}
    if body.item_ids is not None:
        if any(item_id not in by_id for item_id in body.item_ids):
            raise errors.selection_invalid("item_ids")
        items = [by_id[item_id] for item_id in dict.fromkeys(body.item_ids)]
    request = CreateExecutionRequest(
        name=body.name,
        scope="items",
        item_ids=[item.item_id for item in items],
        responsible_id=body.responsible_id,
        modality=body.modality,
        instructions=body.instructions,
        start=body.start,
    )
    try:
        return await create_ad_hoc(session, ctx, request, corrects=original)
    except IntegrityError as exc:
        if getattr(getattr(exc.orig, "diag", None), "constraint_name", None) == EXECUTION_CORRECTION_INDEX:
            active = await repository.get_correction_of(session, company_id=ctx.company_id, execution_id=original.id)
            raise errors.already_corrected(format_code(active.code_number)) from None
        raise
