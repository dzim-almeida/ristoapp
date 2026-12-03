"""The CMV of a period of days (Stock-Count 23; count decisions 85 and 130 to 135). Admin only,
computed on read.

The complete counts, not reversed, cut the time into closed windows. Every line of a window goes to
its operational day, held inside the days of the window (D1), so the days of a window add up to its
CMV. The lines that are not of a count, and the raw of the recipe of each completed order, have a
known day; the rest of the window is spread over its days, by the expected sales or evenly. After
the last cut, a day is its known part plus the daily rest of the last closed window.
"""

from collections import defaultdict
from dataclasses import dataclass, field
from datetime import UTC, date, datetime, time, timedelta
from decimal import ROUND_HALF_UP, Decimal
from zoneinfo import ZoneInfo

from sqlalchemy.ext.asyncio import AsyncSession

from src.modules.auth.public import SecurityContext
from src.modules.inventory.public import MovementType, get_daily_ledger_totals
from src.modules.production.public import get_completed_order_costs
from src.modules.sales.public import SalesDay, SalesWindow, get_sales_period
from src.modules.stock_count import errors
from src.modules.stock_count.constants import CMV_PERIOD_MAX_DAYS, DEFAULT_TIMEZONE, OPERATIONAL_DAY_START_HOUR
from src.modules.stock_count.database import repository
from src.modules.stock_count.schemas.cmv import (
    CmvDayOut,
    CmvDayStatus,
    CmvPeriodOut,
    CmvQuery,
    CmvSeal,
    CmvSpread,
    CmvWindowOut,
)
from src.modules.stock_count.services.divergence import CENTS, HUNDRED

_ZERO = Decimal(0)
_ZONE = ZoneInfo(DEFAULT_TIMEZONE)  # decision 9
_SHIFT = timedelta(hours=OPERATIONAL_DAY_START_HOUR)
# Lines written by a count: what is left of a window after the parts with a known day (133)
_COUNT_TYPES = {MovementType.COUNT_CONSUMPTION, MovementType.COUNT_SURPLUS}


def operational_day(moment: datetime) -> date:
    """The day from 4 a.m. to 4 a.m., local (count decision 131)."""
    return (moment.astimezone(_ZONE) - _SHIFT).date()


def _day_start(day: date) -> datetime:
    return datetime.combine(day, time(OPERATIONAL_DAY_START_HOUR), tzinfo=_ZONE).astimezone(UTC)


def _money(value: Decimal) -> Decimal:
    return value.quantize(CENTS, rounding=ROUND_HALF_UP)


def _days(first: date, last: date) -> list[date]:
    return [first + timedelta(days=n) for n in range((last - first).days + 1)]


@dataclass
class _Window:
    """A closed window (cuts[index], cuts[index + 1]] or, with `end` None, the time after the last cut."""

    start: datetime
    end: datetime | None
    first_day: date
    last_day: date | None
    known: dict[date, Decimal] = field(default_factory=lambda: defaultdict(lambda: _ZERO))
    total: Decimal = _ZERO

    def place(self, day: date) -> date:
        """D1: a line is held inside the days of its window."""
        day = max(day, self.first_day)
        return min(day, self.last_day) if self.last_day is not None else day

    @property
    def days(self) -> list[date]:
        assert self.last_day is not None
        return _days(self.first_day, self.last_day)

    @property
    def rest(self) -> Decimal:
        return self.total - sum(self.known.values(), _ZERO)


def _spread(window: _Window, sales: dict[date, SalesDay]) -> tuple[dict[date, Decimal], CmvSpread]:
    """Count decision 133: the known part on its day, the rest by the expected sales when every
    day has a one-day posting, else evenly; the last day takes the cents."""
    days = window.days
    weights = {day: sum((item.value for item in sales[day].items), _ZERO) for day in days if day in sales}
    by_sales = len(weights) == len(days) and all(sales[day].single_day for day in days) and sum(weights.values()) > 0
    spread = CmvSpread.SALES if by_sales else CmvSpread.EVEN
    if not by_sales:
        weights = dict.fromkeys(days, Decimal(1))
    weight_sum, rest = sum(weights.values(), _ZERO), window.rest
    values = {day: _money(window.known[day] + rest * weights[day] / weight_sum) for day in days[:-1]}
    values[days[-1]] = _money(window.total) - sum(values.values(), _ZERO)
    return values, spread


async def _sales_days(session: AsyncSession, ctx: SecurityContext, windows: list[_Window]) -> dict[date, SalesDay]:
    """The sales of the days of the windows that may be spread by them, in pieces of up to 366 days."""
    eligible = [window for window in windows if len(window.days) <= CMV_PERIOD_MAX_DAYS]
    if not eligible:
        return {}
    first, last = min(w.first_day for w in eligible), max(w.last_day for w in eligible if w.last_day is not None)
    result: dict[date, SalesDay] = {}
    while first <= last:
        piece_end = min(last, first + timedelta(days=CMV_PERIOD_MAX_DAYS - 1))
        period = await get_sales_period(session, ctx, SalesWindow(start=first, end=piece_end))
        result.update({day.day: day for day in period.days})
        first = piece_end + timedelta(days=1)
    return result


def _validate(query: CmvQuery) -> None:
    today = operational_day(datetime.now(UTC))
    if query.start > query.end or (query.end - query.start).days + 1 > CMV_PERIOD_MAX_DAYS or query.end > today:
        raise errors.cmv_period_invalid()


def _cuts_by_day(cuts: list[datetime]) -> list[datetime]:
    """D2: two cuts on the same day, the last one counts."""
    last: dict[date, datetime] = {}
    for cut in cuts:
        last[operational_day(cut)] = max(cut, last.get(operational_day(cut), cut))
    return sorted(last.values())


async def get_period_cmv(session: AsyncSession, ctx: SecurityContext, query: CmvQuery) -> CmvPeriodOut:
    _validate(query)
    cuts = _cuts_by_day(await repository.complete_cuts(session, company_id=ctx.company_id))
    windows = [
        _Window(start=cuts[i], end=cuts[i + 1], first_day=operational_day(cuts[i]) + timedelta(days=1), last_day=operational_day(cuts[i + 1]))
        for i in range(len(cuts) - 1)
    ]  # fmt: skip
    after = _Window(start=cuts[-1], end=None, first_day=operational_day(cuts[-1]) + timedelta(days=1), last_day=None) if cuts else None
    estimating = after is not None and bool(windows) and query.end >= after.first_day
    needed = [i for i, w in enumerate(windows) if w.first_day <= query.end and w.last_day is not None and w.last_day >= query.start]
    if estimating:
        needed = sorted({*needed, len(windows) - 1})
    if needed:
        await _read_lines(session, ctx, cuts, windows, after, needed, query, estimating)
    sales = await _sales_days(session, ctx, [windows[i] for i in needed])

    by_day: dict[date, tuple[CmvDayStatus, Decimal | None, Decimal | None]] = {}
    window_out = []
    for i in needed:
        window = windows[i]
        values, spread = _spread(window, sales)
        whole = window.first_day >= query.start and window.last_day is not None and window.last_day <= query.end
        status = CmvDayStatus.EXACT if whole else CmvDayStatus.PRORATED
        for day, value in values.items():
            by_day[day] = (status, value, _money(window.known[day]))
        if window.first_day <= query.end and window.last_day is not None and window.last_day >= query.start:
            assert window.end is not None and window.last_day is not None
            window_out.append(
                CmvWindowOut(
                    start=window.start, end=window.end, first_day=window.first_day, last_day=window.last_day,
                    total=_money(window.total), known=_money(sum(window.known.values(), _ZERO)), spread=spread,
                )  # fmt: skip
            )
    if estimating:
        assert after is not None
        last = windows[-1]
        daily_rest = last.rest / len(last.days)
        for day in _days(max(after.first_day, query.start), query.end):
            by_day[day] = (CmvDayStatus.ESTIMATED, _money(after.known[day] + daily_rest), _money(after.known[day]))

    days = []
    for day in _days(query.start, query.end):
        status, value, known = by_day.get(day, (CmvDayStatus.NONE, None, None))
        days.append(CmvDayOut(day=day, status=status, value=value, known=known))
    return await _period(session, ctx, query, days, window_out)


async def _read_lines(
    session: AsyncSession,
    ctx: SecurityContext,
    cuts: list[datetime],
    windows: list[_Window],
    after: _Window | None,
    needed: list[int],
    query: CmvQuery,
    estimating: bool,
) -> None:
    """Fill the known parts and the totals of the windows from the first needed one on."""
    low, high = needed[0], needed[-1]
    start = cuts[low]
    end = _day_start(query.end + timedelta(days=1)) if estimating else cuts[high + 1]
    breaks = [cut for cut in cuts[low + 1 :] if cut <= end]
    every = [*windows, after]

    def window_of(segment: int) -> _Window | None:
        return every[low + segment] if low + segment < len(every) else None

    for line in await get_daily_ledger_totals(
        session, ctx, start=start, end=end, timezone=DEFAULT_TIMEZONE, day_start_hour=OPERATIONAL_DAY_START_HOUR,
        breaks=breaks,
    ):  # fmt: skip
        window = window_of(line.segment)
        if window is None:
            continue
        window.total -= line.value
        if line.movement_type not in _COUNT_TYPES:
            window.known[window.place(line.day)] -= line.value
    # The raw of the recipe of an order has its day: the day it was completed (D5)
    for order in await get_completed_order_costs(session, ctx, start=start, end=end):
        window = window_of(sum(1 for cut in breaks if cut < order.closed_at))
        if window is not None:
            window.known[window.place(operational_day(order.closed_at))] += order.raw_value


async def _period(
    session: AsyncSession, ctx: SecurityContext, query: CmvQuery, days: list[CmvDayOut], windows: list[CmvWindowOut]
) -> CmvPeriodOut:
    valued = [day for day in days if day.value is not None]
    inexact = [day for day in valued if day.status in (CmvDayStatus.PRORATED, CmvDayStatus.ESTIMATED)]
    statuses = {day.status for day in valued}
    seal = None
    if valued:
        seal = CmvSeal.ESTIMATED if CmvDayStatus.ESTIMATED in statuses else CmvSeal.PRORATED if inexact else CmvSeal.EXACT
    total = _money(sum((day.value for day in valued if day.value is not None), _ZERO)) if valued else None
    without = len(days) - len(valued)
    revenue = (await get_sales_period(session, ctx, SalesWindow(start=query.start, end=query.end))).revenue
    percent = None
    if total is not None and revenue is not None and revenue > 0 and without == 0:
        percent = (total / revenue * HUNDRED).quantize(CENTS, rounding=ROUND_HALF_UP)
    return CmvPeriodOut(
        start=query.start, end=query.end, seal=seal, total=total, inexact_days=len(inexact),
        inexact_value=_money(sum((day.value for day in inexact if day.value is not None), _ZERO)), days_without_cmv=without,
        revenue=revenue, cmv_percent=percent, days=days, windows=windows,
    )  # fmt: skip
