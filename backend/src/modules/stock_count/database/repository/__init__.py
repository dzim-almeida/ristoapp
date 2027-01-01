"""Queries and writes of the stock count module, one file per aggregate. Every function filters by
company_id and none of them commits: the transaction belongs to the use case. The names are
re-exported here, so callers keep using `repository.<name>`."""

from src.modules.stock_count.database.repository.common import (
    LIVE_ROUND_STATUSES,
    OVERLAP_STATUSES,
    contains,
    escape_like,
    next_code_number,
    plain,
)
from src.modules.stock_count.database.repository.drafts import delete_review_draft, get_review_draft, portions_of_items
from src.modules.stock_count.database.repository.executions import (
    add_execution,
    add_frozen,
    add_rounds,
    cards_of_execution,
    cards_of_user_in,
    get_card,
    correction_links,
    executions_progress,
    get_execution,
    groups_progress,
    items_of_execution,
    last_saved_at,
    list_executions,
    moved_counts,
    overlaps,
    overview_counts,
)
from src.modules.stock_count.database.repository.items import (
    clear_round,
    get_item,
    home_cards,
    items_of_home_card,
    items_of_home_cards_of,
    get_round_label,
    groups_of_items,
    item_of_stock_item,
    labels_of_rounds,
    labels_read_counts,
    list_items,
    live_rounds,
    measurement_span,
    measurements_of_rounds,
    other_open_executions,
    pots_weighed_counts,
    replace_measurements,
)
from src.modules.stock_count.database.repository.review import (
    accuracy_counts,
    get_correction_of,
    list_events,
    recount_counts,
    result_rows,
    rounds_of_item,
)
from src.modules.stock_count.database.repository.validation import (
    label_names,
    labels_missing,
    later_counts,
    parts_of_rounds,
    pot_labels_of_execution,
    previous_marked_at,
    read_portions,
)
from src.modules.stock_count.database.repository.report import (
    ClosingRow,
    ConsumptionWindow,
    CountedRound,
    closing_item_groups,
    closing_item_ids,
    closing_markers,
    completed_closings,
    consumption_windows,
    counted_rounds_of_items,
    last_complete_cut,
    last_completed_execution,
    partial_counts_between,
    previous_rounds,
    returns_not_found,
    unmeasured_items,
)
from src.modules.stock_count.database.repository.closings import (
    add_closing_items,
    clear_measured_by,
    closing_refs,
    get_open_closing,
    get_open_late,
    has_closing_started_after,
    missing_at_closing,
    missing_counts,
    set_measured_by,
)
from src.modules.stock_count.database.repository.item_replacement import (
    closings_missing_item,
    group_links_of_item,
    open_count_items_of,
    open_counts_that_measured,
)
