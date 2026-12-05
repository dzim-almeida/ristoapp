"""Public contract of the stock_count module, read by the dashboard (Stock-Count 29).

Rules for this file: functions and types only, never ORM models; nothing here commits; the
functions check no role (the caller decided the access). The calendar rules go out too, so the
dashboard speaks the same operational day as the period CMV (D6).
"""

from src.modules.stock_count.constants import CMV_PERIOD_MAX_DAYS, DEFAULT_TIMEZONE, OPERATIONAL_DAY_START_HOUR
from src.modules.stock_count.schemas.cmv import (
    CmvDayOut,
    CmvDayStatus,
    CmvPeriodOut,
    CmvQuery,
    CmvSeal,
    CmvSpread,
    CmvWindowOut,
)
from src.modules.stock_count.schemas.report import CountReportOut, ReportBand, ReportItemOut, WeekCmvOut
from src.modules.stock_count.services.closing_day import keep_last_cut_per_day, operational_day
from src.modules.stock_count.services.cmv import get_period_cmv
from src.modules.stock_count.services.contract import CountPendings, CountRef, get_count_pendings, get_recent_counts
from src.modules.stock_count.services.report import get_report as get_count_report

__all__ = [
    # The period CMV (Stock-Count 23)
    "CmvDayOut",
    "CmvDayStatus",
    "CmvPeriodOut",
    "CmvQuery",
    "CmvSeal",
    "CmvSpread",
    "CmvWindowOut",
    "get_period_cmv",
    # The report of a count (Stock-Count 18)
    "CountReportOut",
    "ReportBand",
    "ReportItemOut",
    "WeekCmvOut",
    "get_count_report",
    # The latest counts and the pendings (Stock-Count 29)
    "CountPendings",
    "CountRef",
    "get_count_pendings",
    "get_recent_counts",
    # Calendar rules (Stock-Count 29 D6; Stock-Count 31)
    "CMV_PERIOD_MAX_DAYS",
    "DEFAULT_TIMEZONE",
    "OPERATIONAL_DAY_START_HOUR",
    "keep_last_cut_per_day",
    "operational_day",
]
