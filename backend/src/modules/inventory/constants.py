"""Constants of the inventory module."""

from decimal import Decimal

CATEGORY_NAME_MAX_LENGTH = 80
CATEGORY_LIMIT_PER_COMPANY = 200  # bounds GET /categories/options (decision 18)

# Plan §2. Order kept in the response of POST /categories/suggested.
SUGGESTED_CATEGORIES = ("Laticínios", "Carnes", "Hortifrúti", "Secos", "Bebidas", "Descartáveis")

# Item groups (Inventory 46; groups decisions 2 and 10)
GROUP_NAME_MAX_LENGTH = 80  # = CATEGORY_NAME_MAX_LENGTH: a migrated group takes its category's name
GROUPS_PER_COMPANY_MAX = 10  # the system group counts; only the system may go past it
CATEGORIES_PER_GROUP_MAX = 15
PRODUCTION_GROUP_NAME = "Preparos"  # system group of the produced items (ADR-005)
RESERVED_GROUP_NAMES = (PRODUCTION_GROUP_NAME, "Produção")  # the old name stays reserved
GROUP_FILTER_MAX = 100  # group_id values in GET /items and /items/summary (Inventory 47 D8)

ITEM_NAME_MAX_LENGTH = 120
UNIT_CHANGE_RECIPES_MAX = 500  # recipe quantities corrected in one change of unit (Inventory 63 §4.2)
SKU_MAX_LENGTH = 40
SKU_PATTERN = r"^[A-Za-z0-9 ._/-]+$"
DESCRIPTION_MAX_LENGTH = 1000
PACKAGE_NAME_MAX_LENGTH = 60
PACKAGES_PER_ITEM_MAX = 20

QUANTITY_PLACES = Decimal("0.001")  # typed and displayed quantities
BASE_PLACES = Decimal("0.0001")  # stored base quantities and factors
MONEY_PLACES = Decimal("0.01")
CORRECTION_FACTOR_PLACES = Decimal("0.01")  # default FC of an item (Inventory 11 D1)
UNIT_COST_PLACES = Decimal("0.00000001")  # cost per base unit (plan §5)
DISPLAY_COST_PLACES = Decimal("0.0001")  # cost per display unit in responses

CRITICAL_RATIO = Decimal("0.5")  # decision 11

SIMILARITY_MIN = 0.4  # Inventory 02 §6.7.4, calibrated on 2026-10-07
WORD_SIMILARITY_MIN = 0.8
SIMILAR_ITEMS_LIMIT = 5
SIMILAR_MIN_NORMALIZED_LENGTH = 3

ITEM_SEARCH_MAX_LENGTH = 120

# Stock ledger (Transactions 01, decisions 6, 14 and 17)
REPLACED_NAME_TIMEZONE = "America/Sao_Paulo"  # the day in the name of a replaced item (Inventory 62 §6.5)
MOVEMENT_REASON_MAX_LENGTH = 500  # reason, or the justification of a reversal
MOVEMENT_REASON_MIN_LENGTH = 3  # the reason typed on a Saída, Perda or Ajuste (decision 17)
MOVEMENT_NOTES_MAX_LENGTH = 1000
ACTOR_NAME_MAX_LENGTH = 150
MOVEMENT_REASON_TYPED_MAX_LENGTH = 200
MOVEMENT_CODE_LENGTH = 8  # "MV-" + the first 8 hex chars of the id (decision 29)
# Lines a reversal may undo, once and in full (decision 11); values of MovementType
# The four types made by hand, and undone by the admin (count decisions 102, 160 and 164)
REVERSIBLE_TYPES = frozenset({"purchase", "production_use", "waste", "stock_adjustment"})
DECLARED_LOSS_NOTES_MAX_LENGTH = 500
MOVEMENT_HISTORY_SEARCH_MAX_LENGTH = 120
REVERSAL_REASON_MIN_LENGTH = 10  # justification of a reversal (decision 14)

# References to another module's document (Inventory 14)
REFERENCE_CODE_MAX_LENGTH = 30  # "OP-2026-084"

# Conservation modes (Inventory 16; production decision 52)
CONSERVATION_MODE_NAME_MAX_LENGTH = 40
TEMPERATURE_RANGE_MAX_LENGTH = 40
CONSERVATION_MODES_ACTIVE_MAX = 10
HOURS_PER_DAY = 24
SHELF_LIFE_HOURS_MAX = 365 * HOURS_PER_DAY  # 8760: from 1 hour to 365 days (decision 53)
# (name, temperature range, default hours, ceiling hours) — RDC 216: 4.8.17 and 4.8.15 (decision 52).
# The ceilings still wait for the restaurant's food safety officer (P24).
SUGGESTED_CONSERVATION_MODES: tuple[tuple[str, str, int, int | None], ...] = (
    ("Refrigerado", "até 4 °C", 72, 120),
    ("Congelado", "−18 °C ou menos", 720, None),
    ("Quente", "acima de 60 °C", 4, 6),
)

# Lots, portions and allocations (Inventory 17; production decisions 43 to 51, 58)
EXPIRING_SOON_HOURS = 24  # "Vence em breve" (decision 58)
LOT_SEARCH_MAX_LENGTH = 120
# Label readings (Inventory 30 and 38)
LABEL_USES_SHOWN = 20  # readings a label shows, not reversed, for the admin to reverse (Inventory 38)

EXPIRED_LOSS_REASON = "Validade vencida"  # fixed reason of "Descartar lote" (decision 69)
COUNT_DISCARD_EXPIRED_LABEL = "Vencida"  # the cause of an expired label discarded by a count (count decision 171)

# --- suppliers (Inventory 52) ---
SUPPLIER_NAME_MAX_LENGTH = 120  # 2 to 120 characters (original doc §3)
SUPPLIER_DESCRIPTION_MAX_LENGTH = 500
VENDOR_NAME_MAX_LENGTH = 150  # as PersonName
VENDORS_PER_SUPPLIER_MAX = 10
SUPPLIERS_PER_ITEM_MAX = 20  # same ceiling as the packages of an item (Inventory 53 D10)
SUPPLIER_SAVE_ITEM_CHANGES_MAX = 100  # operations of the items block of the single save; the page_size ceiling
