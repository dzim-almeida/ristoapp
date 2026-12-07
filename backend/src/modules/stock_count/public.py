"""Public contract of the stock_count module, read by the dashboard (Stock-Count 33).

Rules for this file: functions and types only, never ORM models; nothing here commits; the
functions check no role (the caller decided the access). The dashboard reads the closed cycles
(with the purchases apart from the initial balances), the closings, the report of a count, the
pendings and the sales window of a cycle, and nothing else.
"""

from src.modules.stock_count.constants import SALES_COMPARISON_ENABLED
from src.modules.stock_count.schemas.cmv import CycleEndOut, CycleOut, CyclePartsOut, CycleRevisionOut
from src.modules.stock_count.schemas.report import CountReportOut, ReportBand, ReportItemOut
from src.modules.stock_count.services.cmv import sales_window_of
from src.modules.stock_count.services.contract import (
    ClosingRef,
    CountPendings,
    CycleSummary,
    get_closings,
    get_count_pendings,
    get_recent_cycles,
)
from src.modules.stock_count.services.report import get_report as get_count_report

__all__ = [
    # The closed cycles, exactly as the CMV routes show them (Stock-Count 30)
    "CycleOut",
    "CycleEndOut",
    "CyclePartsOut",
    "CycleRevisionOut",
    "CycleSummary",
    "get_recent_cycles",
    # The closings, complete or not (decisions 10, 88 and 96)
    "ClosingRef",
    "get_closings",
    # The report of a count and the pendings of the counts
    "CountReportOut",
    "ReportItemOut",
    "ReportBand",
    "get_count_report",
    "CountPendings",
    "get_count_pendings",
    # The sales days of a cycle, the same rule as the CMV % (count decision 147)
    "sales_window_of",
    "SALES_COMPARISON_ENABLED",
]
