"""Limits and the code format of the purchasing module (Purchasing 01 §6.1)."""

CODE_PREFIX = "CP-"
CODE_MIN_DIGITS = 4  # CP-0001 ... CP-9999, CP-10000 (decision 10): per company, never reused
PURCHASE_NAME_MAX_LENGTH = 120
PURCHASE_NAME_MIN_LENGTH = 2
PURCHASE_DESCRIPTION_MAX_LENGTH = 500
PURCHASE_ITEMS_MAX = 100  # lines per purchase; the same ceiling as page_size and the supplier save
REASON_MIN_LENGTH = 10  # cancel, cancel receipt and correction (as the ledger reversal, decision 14)
REASON_MAX_LENGTH = 500  # as MOVEMENT_REASON_MAX_LENGTH of the inventory
ACTOR_NAME_MAX_LENGTH = 150  # as the ledger
ITEM_NAME_MAX_LENGTH = 120  # copies of the inventory, sized as there
ITEM_SKU_MAX_LENGTH = 40
PACKAGE_NAME_MAX_LENGTH = 60
SUPPLIER_NAME_MAX_LENGTH = 120
MOVEMENT_CODE_MAX_LENGTH = 20  # "MV-..." of the ledger


DEFAULT_TIMEZONE = "America/Sao_Paulo"  # D4: the same zone the Contagem uses (stock_count decision 9)
TIMEZONE_MAX_LENGTH = 40
PURCHASE_LISTS_MAX = 50  # per company (Purchasing 10 D7)
PURCHASE_LIST_ITEMS_MAX = 100
CALENDAR_LOOKAHEAD_DAYS = 400  # horizon to find the next dates (a monthly list always has one in 31 days)

RECOMMENDATION_WINDOW_MIN_DAYS = 14  # decision 19: the consumption of the last 14 days of cycles, at least
RECOMMENDATION_TARGET_DAYS = 7  # the coverage under which an item is "important"
RECOMMENDATIONS_MAX = 50  # fixed limit of the list (api-contract.md §4.7)


def format_code(number: int) -> str:
    return f"{CODE_PREFIX}{number:0{CODE_MIN_DIGITS}d}"
