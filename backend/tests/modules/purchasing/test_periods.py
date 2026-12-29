"""Local days and months as UTC instants (Purchasing 12 §10, cases 27 to 29): pure functions."""

from datetime import UTC, date, datetime

from src.modules.purchasing.services.periods import day_range, month_range

SP = "America/Sao_Paulo"


def test_a_range_of_days_runs_from_local_midnight_to_the_next_local_midnight():
    """Case 27."""
    assert day_range(date(2026, 12, 1), date(2026, 12, 31), SP) == (
        datetime(2026, 12, 1, 3, tzinfo=UTC), datetime(2027, 1, 1, 3, tzinfo=UTC),
    )  # fmt: skip


def test_open_ends_stay_open():
    """Case 28."""
    assert day_range(None, None, SP) == (None, None)
    assert day_range(date(2026, 12, 1), None, SP) == (datetime(2026, 12, 1, 3, tzinfo=UTC), None)


def test_the_month_turns_at_local_midnight():
    """Case 29: 23:59 of 31/12 and 00:00 of 01/01, both in São Paulo."""
    december = month_range(datetime(2027, 1, 1, 2, 59, tzinfo=UTC), SP)
    january = month_range(datetime(2027, 1, 1, 3, 0, tzinfo=UTC), SP)

    assert december == (date(2026, 12, 1), datetime(2026, 12, 1, 3, tzinfo=UTC), datetime(2027, 1, 1, 3, tzinfo=UTC))
    assert january == (date(2027, 1, 1), datetime(2027, 1, 1, 3, tzinfo=UTC), datetime(2027, 2, 1, 3, tzinfo=UTC))
