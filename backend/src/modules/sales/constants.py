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
    "price": ("valor", "valorunitario", "preco", "precounitario", "vlrunit"),
    "total": ("total", "valortotal", "vlrtotal"),
}


def format_code(year: int, number: int) -> str:
    """VD-2026-001: per company, restarting every year, never reused (decision 5)."""
    return f"{CODE_PREFIX}{year}-{number:0{CODE_MIN_DIGITS}d}"
