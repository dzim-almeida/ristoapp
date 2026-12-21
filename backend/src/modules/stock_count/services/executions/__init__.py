"""Executions: ad hoc counts, routine occurrences, the frozen composition, the first round and the
life cycle (start, assign, cancel) (Stock-Count 04 §6.2).

The stock reference of a round is read only when the execution starts (D1); nothing here writes
the ledger (decision 1).

One file per use case; the names are re-exported here, so callers keep importing from
`services.executions`.
"""

from src.modules.stock_count.services.executions.common import (
    RESPONSIBLE_ROLES,
    RESULT_STATUSES,
    WORKING_STATUSES,
)
from src.modules.stock_count.services.executions.reading import (
    cook_execution_out,
    execution_out,
    execution_out_for,
    get_execution,
    get_or_404,
    list_executions,
)
from src.modules.stock_count.services.executions.writing import card_responsible_name, freeze, open_first_rounds, responsible_name
from src.modules.stock_count.services.executions.ad_hoc import create_ad_hoc, preview, start
from src.modules.stock_count.services.executions.occurrences import cancel_occurrence, start_occurrence
from src.modules.stock_count.services.executions.life_cycle import assign, cancel, reassign
