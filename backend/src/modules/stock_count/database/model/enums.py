"""Constraint and index names the services catch, and the enums of the module."""

from __future__ import annotations

from enum import StrEnum


GROUP_UNIQUE_NAME_CONSTRAINT = "uq_stock_count_groups_company_name"
ROUTINE_UNIQUE_NAME_CONSTRAINT = "uq_stock_count_routines_company_name"
EXECUTION_ROUTINE_DATE_INDEX = "uq_stock_count_executions_routine_date"
EXECUTION_OPEN_PER_ROUTINE_INDEX = "uq_stock_count_executions_open_per_routine"
EXECUTION_CORRECTION_INDEX = "uq_stock_count_executions_correction"
EXECUTION_OPEN_CLOSING_INDEX = "uq_stock_count_executions_open_closing"
EXECUTION_OPEN_LATE_INDEX = "uq_stock_count_executions_open_late"
ROUND_LIVE_PER_ITEM_INDEX = "uq_stock_count_rounds_live_per_item"


class Modality(StrEnum):
    BLIND = "blind"  # the default (decision 17)
    OPEN = "open"


class Frequency(StrEnum):
    DAILY = "daily"
    WEEKLY = "weekly"
    BIWEEKLY = "biweekly"
    MONTHLY = "monthly"


class RoutineStatus(StrEnum):
    ACTIVE = "active"
    PAUSED = "paused"


class ExecutionStatus(StrEnum):
    DRAFT = "draft"
    IN_PROGRESS = "in_progress"
    AWAITING_VALIDATION = "awaiting_validation"
    COMPLETED = "completed"
    CANCELLED = "cancelled"


OPEN_STATUSES = (ExecutionStatus.IN_PROGRESS, ExecutionStatus.AWAITING_VALIDATION)


class ExecutionKind(StrEnum):
    CLOSING = "closing"  # every item, closes a cycle (count decisions 142 and 144)
    REGULAR = "regular"  # partial or corrective: updates the stock, never closes a cycle (143)
    LATE = "late"  # an item missed by a closing, dated at its cut (145)


class ExecutionScope(StrEnum):
    ROUTINE = "routine"
    ALL = "all"
    CATEGORIES = "categories"
    GROUPS = "groups"
    ITEMS = "items"
    ITEM_GROUPS = "item_groups"  # a partial count by item group (remodeling decision 186)


class ItemStatus(StrEnum):
    PENDING = "pending"
    COUNTED = "counted"
    EXCLUDED = "excluded"


class RoundKind(StrEnum):
    INITIAL = "initial"
    RECOUNT = "recount"


class RoundStatus(StrEnum):
    OPEN = "open"
    SUBMITTED = "submitted"
    SUPERSEDED = "superseded"


class EventType(StrEnum):
    STARTED = "started"
    SUBMITTED = "submitted"
    ASSIGNED = "assigned"
    ITEM_EXCLUDED = "item_excluded"
    CANCELLED = "cancelled"
    RECOUNT_REQUESTED = "recount_requested"
    VALIDATED = "validated"
    DAY_CANCELLED = "day_cancelled"
    REVERSED = "reversed"  # Stock-Count 17
    SURPLUS_ACCEPTED = "surplus_accepted"  # Stock-Count 28
    LABEL_RETURNED = "label_returned"  # Stock-Count 28
    POT_ACCEPTED = "pot_accepted"  # Stock-Count 31: a pot weighed above its balance, accepted (decision 153)
    CARD_REOPENED = "card_reopened"  # Stock-Count 71: a submitted card taken back before the finalization
    SALES_DAY_SET = "sales_day_set"  # Stock-Count 59: the last day of sales of a closing (sales decision 210)


class CauseCode(StrEnum):
    """Closed list of divergence causes (decision 34); the label is the screen's."""

    BREAKAGE = "breakage"
    WASTE = "waste"
    UNLOGGED_CONSUMPTION = "unlogged_consumption"
    UNLOGGED_ENTRY = "unlogged_entry"
    COUNT_ERROR = "count_error"
    UNIDENTIFIED = "unidentified"


class CauseInput(StrEnum):
    """The causes the admin can still pick: "Entrada não lançada" and "Erro de contagem" became
    pendencies (write-off decision 53). The other codes stay in the history."""

    BREAKAGE = CauseCode.BREAKAGE.value
    WASTE = CauseCode.WASTE.value
    UNLOGGED_CONSUMPTION = CauseCode.UNLOGGED_CONSUMPTION.value
    UNIDENTIFIED = CauseCode.UNIDENTIFIED.value


class Completeness(StrEnum):
    COMPLETE = "complete"  # every countable item, none excluded (count decision 115)
    PARTIAL = "partial"


class SurplusStatus(StrEnum):
    WITHIN_TOLERANCE = "within_tolerance"  # write-off decision 50
    ACCEPTED = "accepted"  # above it, accepted with a reason (decision 49)


class LabelOutcome(StrEnum):
    """What the validation did with a label of the count (Stock-Count 16 §6.3)."""

    MISSING = "missing"  # in stock at the marker, not read: "saída sem leitura" (decision 111)
    FOUND_RETURNED = "found_returned"  # used, found and put back (decision 112)
    FOUND_JUSTIFIED = "found_justified"  # used, found and explained: nothing written
    POT = "pot"  # a pot of a whole lot: weighed, or expected and not read (decision 120)


class CounterKind(StrEnum):
    EXECUTION = "execution"


def _values(enum: type[StrEnum]) -> str:
    return ", ".join(f"'{member.value}'" for member in enum)
