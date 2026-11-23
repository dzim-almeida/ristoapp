"""Import of the cash register report (Sales 02 §6.6; decisions 9, 18 to 21 and 23; ADR-002).

The file is read in memory and never stored: the response carries the rows, the hash, the name
and the upload time, and the screen sends them back with the posting. The column profile is the
only thing written, after every check passed.
"""

import hashlib
import logging
import re
import unicodedata
from dataclasses import dataclass, replace
from datetime import UTC, datetime
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation
from pathlib import Path
from typing import Final, Literal

from sqlalchemy.ext.asyncio import AsyncSession

from src.modules.auth.public import SecurityContext
from src.modules.sales import errors
from src.modules.sales.constants import (
    COLUMN_SYNONYMS,
    IMPORT_DUPLICATED_CODES_SHOWN,
    IMPORT_FILE_NAME_MAX_LENGTH,
)
from src.modules.sales.database import repository
from src.modules.sales.database.model import PostingStatus
from src.modules.sales.schemas.imports import (
    ImportColumnsOut,
    ImportedFileOut,
    ImportOut,
    ImportRowOut,
    PostingNoticeOut,
    SkippedRowOut,
)
from src.modules.sales.services import readers
from src.modules.sales.services.codes import normalize_product_code

logger = logging.getLogger(__name__)

INVALID: Final = "INVALID"  # a value that is there but is not a number
_NUMBER = re.compile(r"^-?\d+(\.\d+)?$")
_EXTENSIONS = frozenset({".csv", ".xlsx"})
_FORM_FIELDS = {"code": "code_column", "name": "name_column", "quantity": "quantity_column", "price": "price_column", "total": "total_column"}  # fmt: skip
_REQUIRED = ("code", "name", "quantity")


@dataclass(frozen=True, slots=True)
class ColumnMapping:
    """Header names chosen per field. In the form: None = not sent; "" = sent empty (an absent
    optional column)."""

    code: str | None = None
    name: str | None = None
    quantity: str | None = None
    price: str | None = None
    total: str | None = None

    def sent(self) -> dict[str, str]:
        return {field: getattr(self, field) for field in _FORM_FIELDS if getattr(self, field) is not None}


# --- columns ------------------------------------------------------------------------------------


def normalize_header(header: str) -> str:
    """No accent, lowercase, only letters and digits ("Vlr Unit" -> "vlrunit")."""
    decomposed = unicodedata.normalize("NFKD", header)
    return "".join(char for char in decomposed if char.isalnum() and not unicodedata.combining(char)).lower()


def detect_columns(headers: list[str]) -> ColumnMapping:
    """The first header that matches each field, never reusing one (decision 19)."""
    used: set[int] = set()
    chosen: dict[str, str | None] = {}
    normalized = [normalize_header(header) for header in headers]
    for field, synonyms in COLUMN_SYNONYMS.items():
        chosen[field] = None
        for index, value in enumerate(normalized):
            if index not in used and value in synonyms:
                used.add(index)
                chosen[field] = headers[index]
                break
    return ColumnMapping(**chosen)


def _profile_mapping(profile, headers: list[str]) -> ColumnMapping | None:
    """The saved profile, when every header it names is in the file."""
    if profile is None:
        return None
    mapping = ColumnMapping(
        code=profile.code_column,
        name=profile.name_column,
        quantity=profile.quantity_column,
        price=profile.price_column,
        total=profile.total_column,
    )
    if all(value in headers for value in mapping.sent().values()):
        return mapping
    return None


def choose_columns(
    headers: list[str], profile, form: ColumnMapping | None
) -> tuple[ColumnMapping, Literal["profile", "detected", "form"]]:
    """Form fields over the profile, the profile over the detection (Sales 02 §6.6 step 4)."""
    base = _profile_mapping(profile, headers)
    source: Literal["profile", "detected", "form"] = "profile"
    if base is None:
        base, source = detect_columns(headers), "detected"
    sent = form.sent() if form else {}
    for field, header in sent.items():
        if header and header not in headers:
            raise errors.import_columns_not_found(headers, field=_FORM_FIELDS[field])
        if not header and field in _REQUIRED:
            raise errors.import_columns_not_found(headers, field=_FORM_FIELDS[field])
    if sent:
        base = replace(base, **{field: header or None for field, header in sent.items()})
        source = "form"
    if any(getattr(base, field) is None for field in _REQUIRED):
        raise errors.import_columns_not_found(headers)
    return base, source


# --- values -------------------------------------------------------------------------------------


def parse_number(value: object, places: int) -> Decimal | None | Literal["INVALID"]:
    """A number of the file, half up to `places`. Text with a dot or a comma as the decimal mark,
    never a thousands separator ("1.234,50" is invalid); Excel numbers through repr. None or
    blank = absent."""
    if value is None or (isinstance(value, str) and not value.strip()):
        return None
    if isinstance(value, bool):
        return INVALID
    if isinstance(value, (int, float, Decimal)):
        try:
            number = Decimal(repr(value)) if isinstance(value, float) else Decimal(value)
        except InvalidOperation:
            return INVALID
    else:
        text = str(value).strip()
        if "." in text and "," in text:
            return INVALID
        text = text.replace(",", ".")
        if not _NUMBER.match(text):
            return INVALID
        number = Decimal(text)
    if not number.is_finite():
        return INVALID
    return number.quantize(Decimal(1).scaleb(-places), rounding=ROUND_HALF_UP)


def _text(value: object) -> str:
    """A code or a name as text. A whole number typed in Excel (1577.0) reads as "1577"."""
    if value is None:
        return ""
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    if isinstance(value, (int, float, Decimal)) and not isinstance(value, bool):
        return format(Decimal(repr(value)) if isinstance(value, float) else Decimal(value), "f")
    return str(value).strip()


def parse_rows(table: readers.Table, columns: ColumnMapping) -> tuple[list[ImportRowOut], list[SkippedRowOut]]:
    """Accepted rows and the skipped ones (D3), in file order. Line 1 is the header."""
    headers = [_text(header) for header in table[0]]

    def index(header: str | None) -> int | None:
        return headers.index(header) if header is not None else None

    code_at, name_at, quantity_at = index(columns.code), index(columns.name), index(columns.quantity)
    price_at, total_at = index(columns.price), index(columns.total)
    rows: list[ImportRowOut] = []
    skipped: list[SkippedRowOut] = []
    for line, raw in enumerate(table[1:], start=2):

        def cell(at: int | None) -> object:
            return raw[at] if at is not None and at < len(raw) else None

        code, name = _text(cell(code_at)), _text(cell(name_at))
        reason = None
        if not code:
            reason = "MISSING_CODE"
        elif not name:
            reason = "MISSING_NAME"
        quantity = parse_number(cell(quantity_at), 3)
        if reason is None and (quantity is None or quantity == INVALID or quantity <= 0):
            reason = "INVALID_QUANTITY"
        if reason is not None:
            skipped.append(SkippedRowOut(line=line, code=code, name=name, reason=reason))
            continue
        assert isinstance(quantity, Decimal)
        price = parse_number(cell(price_at), 2)
        total = parse_number(cell(total_at), 2)
        unit_price = price if isinstance(price, Decimal) else None  # D4
        row_total = total if isinstance(total, Decimal) else None
        revenue = row_total
        if revenue is None and unit_price is not None:
            revenue = (unit_price * quantity).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        rows.append(
            ImportRowOut(
                line=line,
                code=code,
                key=normalize_product_code(code),
                name=name,
                quantity=quantity,
                unit_price=unit_price,
                total=row_total,
                revenue=revenue,
            )
        )
    return rows, skipped


def check_duplicates(rows: list[ImportRowOut]) -> None:
    """A repeated key among the accepted rows means a report not grouped by product (decision 20; D7)."""
    seen: set[str] = set()
    repeated: list[str] = []
    for row in rows:
        if row.key in seen and row.key not in repeated:
            repeated.append(row.key)
        seen.add(row.key)
    if repeated:
        raise errors.import_duplicated_codes(repeated[:IMPORT_DUPLICATED_CODES_SHOWN])


def require_rows(table: readers.Table) -> None:
    if len(table) < 2:
        raise errors.import_empty()


def total_units(rows: list[ImportRowOut]) -> Decimal:
    return sum((row.quantity for row in rows), Decimal("0.000"))


def _total_revenue(rows: list[ImportRowOut]) -> Decimal | None:
    revenues = [row.revenue for row in rows if row.revenue is not None]
    return sum(revenues, Decimal("0.00")) if revenues else None


# --- use case -----------------------------------------------------------------------------------


async def import_file(
    session: AsyncSession, ctx: SecurityContext, *, name: str, data: bytes, mapping: ColumnMapping | None
) -> ImportOut:
    """Reads, checks and returns the file; saves the effective column profile (D2). The caller
    commits (§6.8)."""
    extension = Path(name).suffix.lower()
    if extension not in _EXTENSIONS:
        raise errors.import_file_unsupported()
    name = name[:IMPORT_FILE_NAME_MAX_LENGTH]
    sha256 = hashlib.sha256(data).hexdigest()
    uploaded_at = datetime.now(UTC)
    file_format, table = readers.read_rows(data, extension)
    require_rows(table)
    headers = [_text(header) for header in table[0]]
    profile = await repository.get_column_profile(session, company_id=ctx.company_id)
    columns, source = choose_columns(headers, profile, mapping)
    rows, skipped = parse_rows(table, columns)
    check_duplicates(rows)
    if not rows:
        raise errors.import_empty()
    reversed_postings = []
    for posting in await repository.postings_by_hash(session, company_id=ctx.company_id, file_hash=sha256):
        if posting.status == PostingStatus.CONFIRMED:
            raise errors.file_already_posted(posting.id, posting.code, posting.confirmed_at)
        reversed_postings.append(
            PostingNoticeOut(
                posting_id=posting.id, code=posting.code, confirmed_at=posting.confirmed_at, reversed_at=posting.reversed_at
            )
        )
    # Only after every check: a refused file never changes the profile (case 33)
    await repository.save_column_profile(session, company_id=ctx.company_id, actor_id=ctx.user_id, mapping=columns)
    logger.info(
        "sales_import_read",
        extra={
            "company_id": str(ctx.company_id),
            "actor_id": str(ctx.user_id),
            "format": file_format,
            "lines": len(table) - 1,
            "accepted": len(rows),
            "skipped": len(skipped),
        },
    )
    return ImportOut(
        file=ImportedFileOut(name=name, size=len(data), sha256=sha256, uploaded_at=uploaded_at, format=file_format),
        columns=ImportColumnsOut(
            headers=headers,
            code=columns.code or "",
            name=columns.name or "",
            quantity=columns.quantity or "",
            price=columns.price,
            total=columns.total,
            source=source,
        ),
        rows=rows,
        skipped=skipped,
        total_units=total_units(rows),
        total_revenue=_total_revenue(rows),
        reversed_postings=reversed_postings,
    )
