"""Constants of the sales module."""

from decimal import Decimal

CODE_PREFIX = "VD-"
CODE_MIN_DIGITS = 3  # VD-2026-001 ... VD-2026-999, VD-2026-1000 (sales decision 5)
ACTOR_NAME_MAX_LENGTH = 150  # as the ledger
PRODUCT_CODE_MAX_LENGTH = 40
PRODUCT_NAME_MAX_LENGTH = 200
COLUMN_NAME_MAX_LENGTH = 80
FILE_NAME_MAX_LENGTH = 200  # the file name kept with the posting (Sales 02)
FILE_HASH_LENGTH = 64  # SHA-256, lowercase hexadecimal
REVERSAL_REASON_MIN_LENGTH = 10  # decision 8
REVERSAL_REASON_MAX_LENGTH = 400
# Copies of the recipe and of the item, sized as in their modules
RECIPE_CODE_MAX_LENGTH = 20
RECIPE_NAME_MAX_LENGTH = 120
ITEM_NAME_MAX_LENGTH = 120

# Import of the cash register report (Sales 02; decisions 18, 19 and 21)
IMPORT_MAX_BYTES = 5 * 1024 * 1024
IMPORT_MAX_ROWS = 5_000
IMPORT_MAX_UNCOMPRESSED_BYTES = 50 * 1024 * 1024  # .xlsx inflated size
IMPORT_MULTIPART_OVERHEAD = 64 * 1024  # boundaries and text fields around the file
IMPORT_FILE_NAME_MAX_LENGTH = FILE_NAME_MAX_LENGTH
IMPORT_ENCODINGS = ("utf-8-sig", "cp1252")  # decision 18; the second is the Windows fallback
IMPORT_DUPLICATED_CODES_SHOWN = 10
COLUMN_SYNONYMS = {  # normalized header (no accent, lowercase, only letters and digits) -> field
    "code": ("codigo", "cod", "codproduto", "codigodoproduto", "sku"),
    "name": ("nome", "descricao", "produto", "nomedoproduto", "item"),
    "quantity": ("quantidade", "qtd", "qtde", "quant", "qtdvendida"),
    "price": ("valor", "valores", "vlr", "valorunitario", "preco", "precounitario", "vlrunit"),
    "total": ("total", "valortotal", "vlrtotal", "totalvendido", "valortotalvendido", "faturamento"),
}
# A price column with one of these headers may hold the total sold: without a total column, it is asked
# (Sales 30 §6.3; decisions 231 and 232)
AMBIGUOUS_VALUE_HEADERS = ("valor", "valores", "vlr")  # normalized headers
IMPORT_CELL_TEXT_MAX_LENGTH = 40  # the text of a cell that was not read

# Pairing (Sales 03; decisions 25 and 26)
SUGGESTION_HIGH = Decimal("0.8")  # same name or >= 0.8 enters "accept all"
SUGGESTION_REVIEW = Decimal("0.4")  # from 0.4 to 0.8: shown as "review"
PLACEHOLDER_PRICE = Decimal("0.01")  # "R$ 0,01" markers (decision 25)
RESOLVE_MAX_ROWS = 5_000  # as the import
RECIPE_PAGES_MAX = 20  # list_recipes pages read for suggestions: 2,000 recipes (page_size 100)
RECIPE_PAGE_SIZE = 100
RESALE_PAGES_MAX = 5  # list_items pages read for suggestions: 500 resale items
RESALE_PAGE_SIZE = 100

# Manual entry and period (Sales 04; decisions 22, 24 and 29)
PERIOD_MAX_DAYS = 92  # both ends counted (decision 22)
PERIOD_OVERLAPS_SHOWN = 10  # decision 24
OPTIONS_PER_GROUP = 20  # decision 29
OPTIONS_SEARCH_MIN = 2  # shorter text lists the first of each group
OPTIONS_RECIPE_PAGES_MAX = 3  # list_recipes pages read for the recipe filter (Sales 04 D2)
OPTIONS_SEARCH_MAX_LENGTH = 120
MANUAL_LINES_MAX = 200
MANUAL_QUANTITY_MAX = Decimal("999999.999")

# Review (Sales 05)
PRODUCTS_MAX = IMPORT_MAX_ROWS

MISSING_PRODUCTS_SHOWN = 20  # products without value named by the review (Sales 31)

# Reversal and history (Sales 08)
POSTINGS_SEARCH_MAX_LENGTH = 120

# Days without sales (Sales 26; decision 215)
CLOSED_DAYS_MARK_MAX = 31  # one request
CLOSED_DAYS_BACK_MAX = 366  # also the longest list
CLOSED_DAYS_CODES_SHOWN = 3  # posting codes named in the DAY_HAS_SALES message
CLOSED_DAYS_DETAILS_SHOWN = 10
MISSING_DAYS_BACK = 90  # days looked at for missing sales, today included (Sales 40; decision 265)
# As the stock count (count decision 131). `sales` cannot import it: a test compares the two
OPERATIONAL_DAY_START_HOUR = 4
SALES_TIMEZONE = "America/Sao_Paulo"

# Sales status and rhythm (Sales 09; decision 30): code constants, not settings (D6)
RHYTHM_DAYS = {"daily": 1, "weekly": 7, "monthly": 30}
RHYTHM_TOLERANCE_DAYS = {"daily": 1, "weekly": 2, "monthly": 5}
DEFAULT_RHYTHM = "weekly"


def format_code(year: int, number: int) -> str:
    """VD-2026-001: per company, restarting every year, never reused (decision 5)."""
    return f"{CODE_PREFIX}{year}-{number:0{CODE_MIN_DIGITS}d}"
