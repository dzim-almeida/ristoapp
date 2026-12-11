"""Constants of the production module."""

from decimal import Decimal

CODE_PREFIX = "OP-"
CODE_MIN_DIGITS = 3  # OP-2026-001 ... OP-2026-999, OP-2026-1000 (decision 13)
SELECTION_MAX = 20  # recipes per opening (Production 01 D6)
QUANTITY_PLACES = Decimal("0.001")
BASE_PLACES = Decimal("0.0001")
ACTOR_NAME_MAX_LENGTH = 150  # as the ledger
JUSTIFICATION_MIN_LENGTH = 10  # document §2.3; decision 15 extends it to the cancellation
JUSTIFICATION_MAX_LENGTH = 400  # the notes of a declared loss hold up to 500
# Reads (Production 03)
LOW_YIELD_PERCENT = Decimal("-20")  # strictly below: −20.00 is not low (decision 14)
SEARCH_MAX_LENGTH = 120
DISPLAY_COST_PLACES = Decimal("0.0001")  # as the inventory's costs per display unit
# Copies of the recipe, sized as in the recipes module
RECIPE_CODE_MAX_LENGTH = 20
RECIPE_NAME_MAX_LENGTH = 120
CATEGORY_NAME_MAX_LENGTH = 80
# Lots (Production 07): copies of the conservation mode, sized as in the inventory
CONSERVATION_MODE_NAME_MAX_LENGTH = 40
TEMPERATURE_RANGE_MAX_LENGTH = 40
LOTS_TO_USE_SHOWN = 3  # count decision 89
LABELS_PER_ORDER_MAX = 50  # decision 46: portions plus the remainder


def format_code(year: int, number: int) -> str:
    """OP-2026-084: per company, restarting every year, never reused (decision 13)."""
    return f"{CODE_PREFIX}{year}-{number:0{CODE_MIN_DIGITS}d}"


# Shown to the end user in the ledger reason, hence PT-BR
COMPLETION_REASON = "Produção: {recipe_name}"
