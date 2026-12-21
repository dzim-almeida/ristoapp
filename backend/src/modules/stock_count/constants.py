"""Constants of the stock count module (Stock-Count 01 §6.2)."""

DEFAULT_TIMEZONE = "America/Sao_Paulo"  # decision 9; the routine and the execution keep their own column
CODE_PREFIX = "CT-"  # decision 18 (revised): only the execution has a code
CODE_MIN_DIGITS = 4  # CT-0001; wider numbers grow
ACTOR_NAME_MAX_LENGTH = 150  # as the ledger
NAME_MAX_LENGTH = 120  # groups and routines, as the inventory items
COUNT_NAME_MAX_LENGTH = 80  # the name of a count (remodeling decision 188); routines and groups keep 120
TEXT_MAX_LENGTH = 1000  # description and instructions
REASON_MIN_LENGTH = 10  # cancel, exclusion and recount reasons, as the ledger reversal
REASON_MAX_LENGTH = 500  # same ceiling as the ledger reason (inventory MOVEMENT_REASON_MAX_LENGTH)
GROUPS_PER_COMPANY_MAX = 200  # bounds GET /groups/options (api-contract §4.7)
GROUP_ITEMS_MAX = 500
ROUTINE_GROUPS_MAX = 20
INVENTORY_GROUPS_MAX = 20  # ceiling of the item groups a count body names; the inventory limit is lower (10, plus the system group)
EXECUTION_ITEMS_MAX = 1000
MEASUREMENTS_PER_ITEM_MAX = 20  # as the packages of an item
SCHEDULE_WINDOW_PAST_DAYS = 90  # decision 20
SCHEDULE_WINDOW_FUTURE_DAYS = 30
SCHEDULE_RANGE_MAX_DAYS = 31
# Copies of the inventory item, sized as in its module (decision 23)
ITEM_NAME_MAX_LENGTH = 120
ITEM_SKU_MAX_LENGTH = 40
CATEGORY_NAME_MAX_LENGTH = 80
PACKAGE_NAME_MAX_LENGTH = 60
LOT_CODE_MAX_LENGTH = 30
LABEL_NUMBER_MAX = 9999
LABEL_TEXT_MAX_LENGTH = 120  # "Porção 3 de 10" and "OP-2026-084-3"
TIMEZONE_MAX_LENGTH = 40


def format_code(number: int) -> str:
    """CT-0042: per company, never reused (decision 18)."""
    return f"{CODE_PREFIX}{number:0{CODE_MIN_DIGITS}d}"

# Validate and write off (Stock-Count 16), provisional values to calibrate with the client
SURPLUS_TOLERANCE_PERCENT = 1  # of the balance at the marker (write-off decision 50)
SURPLUS_TOLERANCE_FLOOR = 5  # g or ml; zero for units
POT_TOLERANCE_PERCENT = 5  # of the balance of the pot, only upwards (count decision 153)
CONSUMPTION_WARNING_PERCENT = 85  # real below this share of the orders' estimate warns (count decision 113)
DISCARD_CAUSE_MAX_LENGTH = 60  # the label of the unified cause list (Revision 8 D4)
FOUND_LABELS_MAX = 5000  # used labels found in one count: bounds the body of the validation

# Bands of what the count leaves unexplained, over the real consumption (write-off decision 73;
# provisional)
UNEXPLAINED_GREEN_PERCENT = 5
UNEXPLAINED_AMBER_PERCENT = 15

# Period CMV (Stock-Count 23), provisional values to calibrate with the client (count decision 131)
OPERATIONAL_DAY_START_HOUR = 4  # the closing after midnight counts on the right day
CMV_PERIOD_MAX_DAYS = 366

# Sales next to the CMV are kept and switched off (count decision 147; Stock-Count 30 D5)
SALES_COMPARISON_ENABLED = False
