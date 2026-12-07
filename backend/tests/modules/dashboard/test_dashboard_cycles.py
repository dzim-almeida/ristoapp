"""Picking the cycle and naming it (Dashboard 01 §10, cases 1 to 11). Pure: the summaries are built by hand."""

import uuid
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal

import pytest
from pydantic import ValidationError

from src.core.errors import AppError
from src.modules.dashboard.constants import SELECTOR_CYCLES
from src.modules.dashboard.schemas.cycle import CycleQuery
from src.modules.dashboard.services.cycles import cycle_ref, pick_cycle
from src.modules.stock_count.public import CycleEndOut, CycleOut, CyclePartsOut, CycleRevisionOut, CycleSummary
from src.modules.stock_count.schemas.common import CodeRefOut

T0 = datetime(2026, 1, 5, 22, tzinfo=UTC)


def end(closing_id: uuid.UUID, code: str, cut: datetime) -> CycleEndOut:
    return CycleEndOut(execution=CodeRefOut(id=closing_id, code=code), cut_at=cut, day=(cut - timedelta(hours=7)).date())


def summary(start: CycleEndOut, finish: CycleEndOut, revisions=()) -> CycleSummary:
    zero = Decimal("0.00")
    cycle = CycleOut(
        start=start, end=finish, total=zero, parts=CyclePartsOut(
            raw_counted=zero, semi_produced=zero, semi_out=zero, losses=zero, surpluses=zero, adjustments=zero, others=zero
        ), opening_value=zero, entries_value=zero, closing_value=zero, partial_counts=0, revisions=list(revisions),
        revenue=None, cmv_percent=None,
    )  # fmt: skip
    return CycleSummary(cycle, zero, zero)


def chain(count: int, *, gap_after: int | None = None) -> list[CycleSummary]:
    """`count` closed cycles, newest first. After `gap_after` closings (counted from the oldest), one closing is
    skipped, as an incomplete one would be: the two cycles around it do not touch."""
    closings = [end(uuid.uuid4(), f"CT-{n:04d}", T0 + timedelta(days=7 * n)) for n in range(count + 1)]
    cycles = []
    for n in range(1, count + 1):
        start = closings[n - 1] if gap_after is None or n != gap_after + 1 else end(uuid.uuid4(), "CT-9999", closings[n - 1].cut_at)
        cycles.append(summary(start, closings[n]))
    return cycles[::-1]


def test_no_cycle_gives_none():
    """Case 1."""
    assert pick_cycle([], None) is None


def test_an_id_asked_for_with_no_cycle_is_not_found():
    """Case 1b (Dashboard 02): asking for a cycle where there is none is a 404 on the field asked, not an empty answer."""
    with pytest.raises(AppError) as refused:
        pick_cycle([], uuid.uuid4(), field="cmv_cycle")

    assert (refused.value.status_code, refused.value.field) == (404, "cmv_cycle")


def test_without_an_id_the_newest_wins_with_its_neighbour():
    """Case 2."""
    cycles = chain(3)

    picked = pick_cycle(cycles, None)

    assert picked.summary is cycles[0] and picked.previous is cycles[1] and picked.no_previous is None


def test_an_incomplete_closing_in_between_gives_no_previous():
    """Case 3 and 11a: the start of the newer one is not the end of the older one."""
    cycles = chain(2, gap_after=1)

    picked = pick_cycle(cycles, None)

    assert (picked.previous, picked.no_previous) == (None, "not_adjacent")


def test_the_third_cycle_by_id():
    """Case 4."""
    cycles = chain(6)

    picked = pick_cycle(cycles, cycles[2].cycle.end.execution.id)

    assert picked.summary is cycles[2] and picked.previous is cycles[3]


def test_the_eighth_cycle_compares_with_the_ninth():
    """Case 5: the ninth is not in the menu, but it is the `previous` of the eighth."""
    cycles = chain(9)

    picked = pick_cycle(cycles, cycles[SELECTOR_CYCLES - 1].cycle.end.execution.id)

    assert picked.summary is cycles[7] and picked.previous is cycles[8]


@pytest.mark.parametrize("which", ["ninth", "unknown"])
def test_a_cycle_outside_the_menu_is_refused(which):
    """Cases 6 and 7."""
    cycles = chain(9)
    wanted = cycles[8].cycle.end.execution.id if which == "ninth" else uuid.uuid4()

    with pytest.raises(AppError) as refused:
        pick_cycle(cycles, wanted)

    assert (refused.value.status_code, refused.value.code, refused.value.field) == (404, "DASHBOARD_CYCLE_NOT_FOUND", "cycle")


def test_the_only_cycle_has_no_previous():
    """Case 8 and 11a."""
    [only] = chain(1)

    picked = pick_cycle([only], None)

    assert (picked.previous, picked.no_previous) == (None, "first_cycle")


def test_from_and_to_are_the_cuts_plus_one_microsecond():
    """Case 9."""
    start = end(uuid.uuid4(), "CT-0001", datetime(2026, 1, 5, 22, 0, 0, 123456, tzinfo=UTC))
    finish = end(uuid.uuid4(), "CT-0002", datetime(2026, 1, 12, 22, 0, 0, 999999, tzinfo=UTC))

    ref = cycle_ref(summary(start, finish))

    assert ref.from_at == start.cut_at + timedelta(microseconds=1) and ref.from_at.microsecond == 123457
    assert ref.to_at == finish.cut_at + timedelta(microseconds=1) and ref.to_at.microsecond == 0
    assert (ref.start_cut_at, ref.end_cut_at) == (start.cut_at, finish.cut_at)


def test_the_query_refuses_unknown_fields_and_a_bad_uuid():
    """Case 10."""
    assert CycleQuery().cycle is None
    with pytest.raises(ValidationError):
        CycleQuery(unknown="x")
    with pytest.raises(ValidationError):
        CycleQuery(cycle="not-a-uuid")


def test_the_reference_names_the_ending_closing_and_the_days_turn_at_four():
    """Case 11: the id and the code are the final closing's; 03:59 local is the day before."""
    zone_offset = timedelta(hours=3)  # America/Sao_Paulo is UTC-3
    early = datetime(2026, 1, 6, 3, 59, tzinfo=UTC) + zone_offset  # 03:59 local
    start = CycleEndOut(execution=CodeRefOut(id=uuid.uuid4(), code="CT-0001"), cut_at=early, day=date(2026, 1, 5))
    final_id = uuid.uuid4()
    finish = CycleEndOut(execution=CodeRefOut(id=final_id, code="CT-0002"), cut_at=early + timedelta(days=7), day=date(2026, 1, 12))

    ref = cycle_ref(summary(start, finish))

    assert (ref.execution_id, ref.code, ref.start_day, ref.end_day) == (final_id, "CT-0002", date(2026, 1, 5), date(2026, 1, 12))


def test_the_revised_at_is_the_newest_revision():
    """Case 11b."""
    first, second = (datetime(2026, 2, n, tzinfo=UTC) for n in (1, 2))
    revisions = [
        CycleRevisionOut(kind="reversal", at=at, reason="x", item=None, movement_type=None, value=None) for at in (first, second)
    ]
    start, finish = end(uuid.uuid4(), "CT-0001", T0), end(uuid.uuid4(), "CT-0002", T0 + timedelta(days=7))

    assert cycle_ref(summary(start, finish, revisions)).revised_at == second
    assert cycle_ref(summary(start, finish)).revised_at is None
