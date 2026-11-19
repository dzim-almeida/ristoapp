"""Constants of the sales module."""

CODE_PREFIX = "VD-"
CODE_MIN_DIGITS = 3  # VD-2026-001 ... VD-2026-999, VD-2026-1000 (sales decision 5)
ACTOR_NAME_MAX_LENGTH = 150  # as the ledger
PRODUCT_CODE_MAX_LENGTH = 40
PRODUCT_NAME_MAX_LENGTH = 200
COLUMN_NAME_MAX_LENGTH = 80
FILE_NAME_MAX_LENGTH = 200  # the file name kept with the posting (Sales 02)
FILE_HASH_LENGTH = 64  # SHA-256, lowercase hexadecimal
REVERSAL_REASON_MIN_LENGTH = 10  # decision 8, as the ledger reversal (inventory constants)
REVERSAL_REASON_MAX_LENGTH = 400  # the ledger reason holds up to 500 with the prefix (Sales 08)
# Copies of the recipe and of the item, sized as in their modules
RECIPE_CODE_MAX_LENGTH = 20
RECIPE_NAME_MAX_LENGTH = 120
ITEM_NAME_MAX_LENGTH = 120


def format_code(year: int, number: int) -> str:
    """VD-2026-001: per company, restarting every year, never reused (decision 5)."""
    return f"{CODE_PREFIX}{year}-{number:0{CODE_MIN_DIGITS}d}"
