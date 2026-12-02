"""Limits and fixed values of the recipes module."""

from decimal import Decimal

CATEGORY_NAME_MAX_LENGTH = 80
CATEGORY_LIMIT_PER_COMPANY = 200  # bounds GET /categories/options (as Inventory 01)

# Tech-spec decision 25. Order kept in the response of POST /categories/suggested.
SUGGESTED_CATEGORIES = (
    "Entradas",
    "Pratos Principais",
    "Massas",
    "Sobremesas",
    "Bebidas",
    "Bases, Molhos & Caldos",
)

# --- recipes (Tech-spec 02) -------------------------------------------------------------------

RECIPE_NAME_MAX_LENGTH = 120  # = item name: a sub-recipe gives its name to an item
DESCRIPTION_MAX_LENGTH = 1000
SERVING_CONTAINER_MAX_LENGTH = 80
ITEMS_PER_RECIPE_MAX = 50
STEPS_PER_RECIPE_MAX = 50
STEP_TEXT_MAX_LENGTH = 2000
RECIPE_SEARCH_MAX_LENGTH = 120
CODE_PREFIX = "REC-"
CODE_MIN_DIGITS = 3  # REC-001 ... REC-999, REC-1000 (decision 14)

# A final dish is one dish: it has no yield of its own (Tech-spec 13; production review R7)
FINAL_DISH_YIELD_QUANTITY = Decimal(1)
FINAL_DISH_YIELD_UNIT = "un"

# Fixed in this phase (decision 4). The markup default and the CMV and margin bands are
# parameters of the company in the settings module (Tech-spec 17)
MAX_SUB_RECIPE_LEVELS = 5

MONEY_PLACES = Decimal("0.01")
UNIT_COST_PLACES = Decimal("0.00000001")  # per base unit, as the inventory
DISPLAY_COST_PLACES = Decimal("0.0001")
PERCENT_PLACES = Decimal("0.1")
QUANTITY_PLACES = Decimal("0.001")
FACTOR_PLACES = Decimal("0.0001")

# --- shelf lives (Tech-spec 10; production decision 53) ----------------------------------------

SHELF_LIVES_PER_RECIPE_MAX = 10  # the company's limit of active conservation modes
