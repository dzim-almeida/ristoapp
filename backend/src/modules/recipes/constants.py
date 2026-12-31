"""Limits and fixed values of the recipes module."""

from decimal import Decimal

CATEGORY_NAME_MAX_LENGTH = 80
CATEGORY_LIMIT_PER_COMPANY = 200  # bounds GET /categories/options (as Inventory 01)

CATEGORIES_PER_RECIPE_GROUP_MAX = 15  # groups decision 2

# Tech-spec decision 25 and Tech-spec 20 D5: (name, group). Order kept in the response of
# POST /categories/suggested.
SUGGESTED_CATEGORIES = (
    ("Entradas", "dish"),
    ("Pratos Principais", "dish"),
    ("Massas", "dish"),
    ("Sobremesas", "dish"),
    ("Bebidas", "dish"),
    ("Bases, Molhos & Caldos", "production"),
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

# Fixed in this phase (decision 4); the API returns the computed band, never the limits
MAX_SUB_RECIPE_LEVELS = 5
DEFAULT_MARKUP = Decimal("2.80")
HEALTH_PROFITABLE_BELOW = Decimal("28.0")  # CMV% < 28 -> profitable
HEALTH_ALERT_ABOVE = Decimal("35.0")  # CMV% > 35 -> alert; 28..35 balanced
MARGIN_CRITICAL_BELOW = Decimal("20.0")  # margin% < 20 -> critical
MARGIN_TARGET_ABOVE = Decimal("40.0")  # margin% > 40 -> target; 20..40 regular

MONEY_PLACES = Decimal("0.01")
UNIT_COST_PLACES = Decimal("0.00000001")  # per base unit, as the inventory
DISPLAY_COST_PLACES = Decimal("0.0001")
PERCENT_PLACES = Decimal("0.1")
QUANTITY_PLACES = Decimal("0.001")
FACTOR_PLACES = Decimal("0.0001")

# --- shelf lives (Tech-spec 10; production decision 53) ----------------------------------------

SHELF_LIVES_PER_RECIPE_MAX = 10  # the company's limit of active conservation modes

# --- import (Tech-spec 26) ----------------------------------------------------------------------

IMPORT_MAX_BYTES = 5 * 1024 * 1024
IMPORT_MAX_RECIPES = 200  # import decision 33
SHELF_LIFE_MAX_HOURS = 8760  # 365 days, as the CHECK of the table
