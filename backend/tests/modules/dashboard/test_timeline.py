"""The cycles, their months and which of them a period holds (Dashboard 01 §10, cases 01 to 13). Pure."""

import uuid
from datetime import UTC, date, datetime, timedelta

import pytest

from src.modules.dashboard.schemas.common import PeriodKind
from src.modules.dashboard.schemas.periods import PeriodStage
from src.modules.dashboard.services.timeline import build_timeline, select_period
from src.modules.stock_count.public import ClosingRef

NOW = datetime(2026, 12, 10, 15, tzinfo=UTC)


def closing(day: date, *, complete: bool = True) -> ClosingRef:
    return ClosingRef(
        execution_id=uuid.uuid4(), code="CT-0001", cut_at=datetime(day.year, day.month, day.day, 15, tzinfo=UTC), day=day,
        complete=complete, missing_items=0 if complete else 3, last_sales_day=None,
    )  # fmt: skip


def timeline(*days: str, now: datetime = NOW):
    """Complete counts on the days given ("2026-10-26"); one that ends in "!" is incomplete."""
    refs = [closing(date.fromisoformat(day.rstrip("!")), complete=not day.endswith("!")) for day in days]
    return build_timeline(refs, now)


def spans(cycles) -> list[tuple[str, str]]:
    return [(cycle.start.day.isoformat()[5:], cycle.end.day.isoformat()[5:]) for cycle in cycles]


@pytest.mark.parametrize(
    ("start", "end", "days", "month"),
    [
        ("2026-10-26", "2026-11-09", 14, "2026-11"),
        ("2026-11-09", "2026-12-03", 24, "2026-11"),
        ("2026-10-24", "2026-11-07", 14, "2026-11"),  # 7 and 7: the month it ends in
        ("2025-12-31", "2026-01-14", 14, "2026-01"),
        ("2026-01-05", "2026-04-10", 95, "2026-03"),  # 26, 28, 31 and 10
    ],
)
def test_the_month_with_more_days(start, end, days, month):
    """Cases 01 and 02."""
    [cycle] = timeline(start, end).cycles

    assert (cycle.days, cycle.month) == (days, month)


def test_the_segments_are_the_ones_of_the_reads_by_date():
    """The breaks are every cut and now; a cycle is the segment its final cut closes."""
    found = timeline("2026-10-26", "2026-11-09", "2026-12-03")

    assert found.breaks == (*(ref.cut_at for ref in found.closings), NOW)
    assert [cycle.segment for cycle in found.cycles] == [1, 2]


def test_an_incomplete_count_takes_out_two_cycles():
    """Case 03."""
    found = select_period(timeline("2026-10-12", "2026-10-26", "2026-11-09!", "2026-11-20", "2026-12-03"), PeriodKind.LAST_3_CYCLES)

    assert spans(found.cycles) == [("10-12", "10-26"), ("11-20", "12-03")]
    [run] = found.excluded
    assert spans(run) == [("10-26", "11-09"), ("11-09", "11-20")]


def test_the_runs_of_incomplete_cycles():
    """Case 04: two incomplete counts in a row make one run; apart, two."""
    together = timeline("2026-09-01", "2026-09-15", "2026-10-01!", "2026-10-15!", "2026-11-01", "2026-11-15")
    apart = timeline("2026-09-01", "2026-09-15!", "2026-10-01", "2026-10-15", "2026-11-01!", "2026-11-15", "2026-12-01")

    assert [len(run) for run in select_period(together, PeriodKind.YEAR, year=2026).excluded] == [3]
    assert [len(run) for run in select_period(apart, PeriodKind.YEAR, year=2026).excluded] == [2, 2]


def test_the_last_cycle_when_the_newest_count_is_incomplete():
    """Case 05: the newest complete one, and why the newest is not there."""
    found = select_period(timeline("2026-10-26", "2026-11-09", "2026-11-20", "2026-12-03!"), PeriodKind.LAST_CYCLE)

    assert spans(found.cycles) == [("11-09", "11-20")]
    assert [spans(run) for run in found.excluded] == [[("11-20", "12-03")]]


def test_fewer_cycles_than_asked():
    """Case 06."""
    found = select_period(timeline("2026-11-09", "2026-11-20", "2026-12-03"), PeriodKind.LAST_3_CYCLES)

    assert (found.stage, len(found.cycles), found.segments) == (PeriodStage.CLOSED, 2, (1, 2))


def test_november_of_the_specification():
    """Case 07."""
    found = select_period(timeline("2026-10-12", "2026-10-26", "2026-11-09", "2026-12-03"), PeriodKind.MONTH, month="2026-11")

    assert spans(found.cycles) == [("10-26", "11-09"), ("11-09", "12-03")]
    assert (found.stage, found.first_month, found.last_month) == (PeriodStage.CLOSED, "2026-11", "2026-11")


def test_the_last_three_months_end_at_the_last_one_with_a_cycle():
    """Case 08: December has none yet; August has one, out of the range."""
    counts = ("2026-08-10", "2026-08-31", "2026-09-14", "2026-10-12", "2026-11-09", "2026-12-03")
    found = select_period(timeline(*counts), PeriodKind.LAST_3_MONTHS)

    assert (found.first_month, found.last_month) == ("2026-09", "2026-11")
    assert spans(found.cycles)[0] == ("08-31", "09-14") and len(found.cycles) == 4


def test_the_months_around_the_turn_of_the_year():
    found = select_period(timeline("2025-12-01", "2025-12-20", "2026-01-20"), PeriodKind.LAST_3_MONTHS)

    assert (found.first_month, found.last_month, len(found.cycles)) == ("2025-11", "2026-01", 2)


def test_a_year():
    """Case 09: the cycle that starts in the year before and has more days in this one is in it."""
    found = select_period(timeline("2025-11-30", "2025-12-28", "2026-01-20", "2026-02-20"), PeriodKind.YEAR, year=2026)

    assert (len(found.cycles), found.year) == (2, 2026)
    assert spans(found.previous) == [("11-30", "12-28")]


def test_from_one_count_to_another_over_an_incomplete_one():
    """Case 10."""
    line = timeline("2026-10-12", "2026-10-26", "2026-11-09!", "2026-11-20", "2026-12-03")
    found = select_period(line, PeriodKind.CUSTOM, first=line.closings[1], last=line.closings[4])

    assert spans(found.cycles) == [("11-20", "12-03")]
    assert [len(run) for run in found.excluded] == [2]


def test_between_counts_without_a_complete_cycle():
    line = timeline("2026-10-26", "2026-11-09!", "2026-11-20")
    found = select_period(line, PeriodKind.CUSTOM, first=line.closings[0], last=line.closings[2])

    assert (found.stage, found.cycles, found.segments) == (PeriodStage.EMPTY, (), ())


@pytest.mark.parametrize(
    ("counts", "previous", "whole"),
    [
        (("2026-10-02", "2026-10-26", "2026-11-09", "2026-12-03"), 1, True),
        (("2026-10-26", "2026-11-09", "2026-12-03"), 0, False),
        (("2026-10-02", "2026-10-12!", "2026-10-26", "2026-11-09", "2026-12-03"), 0, False),
        (("2026-10-02", "2026-10-10", "2026-10-18!", "2026-10-26", "2026-11-09", "2026-12-03"), 1, False),
    ],
    ids=["whole", "without cycles", "only incomplete ones", "with an incomplete one"],
)
def test_the_month_before(counts, previous, whole):
    """Case 11."""
    found = select_period(timeline(*counts), PeriodKind.MONTH, month="2026-11")

    assert (len(found.previous), found.previous_is_whole) == (previous, whole)


def test_the_same_number_of_cycles_before():
    """Case 12."""
    counts = ("2026-09-01", "2026-09-15", "2026-10-01", "2026-10-15", "2026-11-01", "2026-11-15")
    two_before = select_period(timeline(*counts), PeriodKind.LAST_3_CYCLES)
    one_before = select_period(timeline(*counts), PeriodKind.LAST_CYCLE)
    skipped = select_period(timeline("2026-09-01", "2026-09-15", "2026-10-01!", "2026-10-15", "2026-11-01"), PeriodKind.LAST_CYCLE)

    assert (len(two_before.previous), two_before.previous_is_whole) == (2, False)
    assert (spans(one_before.previous), one_before.previous_is_whole) == ([("10-15", "11-01")], True)
    assert (spans(skipped.previous), skipped.previous_is_whole) == ([("09-01", "09-15")], False)


def test_the_open_cycle_after_an_incomplete_count():
    """Case 13: from the last complete one, over the incomplete one."""
    line = timeline("2026-10-26", "2026-11-09", "2026-11-20!")
    found = select_period(line, PeriodKind.OPEN)

    assert (found.stage, found.open_from, found.segments) == (PeriodStage.OPEN, line.closings[1], (2, 3))
    assert [spans(run) for run in found.excluded] == [[("11-09", "11-20")]]
    assert spans(found.previous) == [("10-26", "11-09")]


@pytest.mark.parametrize(
    ("counts", "stage", "segments"),
    [
        ((), PeriodStage.NO_COUNT, (0,)),
        (("2026-11-09!",), PeriodStage.NO_COUNT, (0, 1)),
        (("2026-11-09",), PeriodStage.FIRST_COUNT, (1,)),
        (("2026-10-26", "2026-11-09!", "2026-11-20"), PeriodStage.OPEN, (3,)),
    ],
    ids=["none", "an incomplete one", "one", "two without a cycle"],
)
def test_without_a_complete_cycle_it_opens_since_the_last_count(counts, stage, segments):
    """Case 15 (D3): two complete counts apart by an incomplete one are not "the first one"."""
    found = select_period(timeline(*counts), None)

    assert (found.period, found.stage, found.segments) == (PeriodKind.OPEN, stage, segments)


def test_the_default_and_the_last_cycle_asked_without_any():
    assert select_period(timeline("2026-10-26", "2026-11-09"), None).period is PeriodKind.LAST_CYCLE
    assert select_period(timeline("2026-11-09"), PeriodKind.LAST_CYCLE).stage is PeriodStage.EMPTY
