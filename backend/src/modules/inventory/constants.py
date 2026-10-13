"""Constants of the inventory module."""

from decimal import Decimal

CATEGORY_NAME_MAX_LENGTH = 80
CATEGORY_LIMIT_PER_COMPANY = 200  # bounds GET /categories/options (decision 18)

# Plan §2. Order kept in the response of POST /categories/suggested.
SUGGESTED_CATEGORIES = ("Laticínios", "Carnes", "Hortifrúti", "Secos", "Bebidas", "Descartáveis")

ITEM_NAME_MAX_LENGTH = 120
SKU_MAX_LENGTH = 40
SKU_PATTERN = r"^[A-Za-z0-9 ._/-]+$"
DESCRIPTION_MAX_LENGTH = 1000
PACKAGE_NAME_MAX_LENGTH = 60
PACKAGES_PER_ITEM_MAX = 20

QUANTITY_PLACES = Decimal("0.001")  # typed and displayed quantities
BASE_PLACES = Decimal("0.0001")  # stored base quantities and factors
MONEY_PLACES = Decimal("0.01")
UNIT_COST_PLACES = Decimal("0.00000001")  # cost per base unit (plan §5)
DISPLAY_COST_PLACES = Decimal("0.0001")  # cost per display unit in responses

CRITICAL_RATIO = Decimal("0.5")  # decision 11

SIMILARITY_MIN = 0.4  # Inventory 02 §6.7.4, calibrated on 2026-10-07
WORD_SIMILARITY_MIN = 0.8
SIMILAR_ITEMS_LIMIT = 5
SIMILAR_MIN_NORMALIZED_LENGTH = 3

ITEM_SEARCH_MAX_LENGTH = 120

# Stock ledger (Transactions 01, decisions 6, 14 and 17)
MOVEMENT_REASON_MAX_LENGTH = 500  # reason, or the justification of a reversal
MOVEMENT_NOTES_MAX_LENGTH = 1000
ACTOR_NAME_MAX_LENGTH = 150
