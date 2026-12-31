"""Bodies of POST /sales/imports (Sales 02 §5)."""

import uuid
from datetime import datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel

FileFormat = Literal["csv", "xlsx"]
SkipReason = Literal["INVALID_QUANTITY", "MISSING_CODE", "MISSING_NAME"]


class ImportedFileOut(BaseModel):
    name: str  # as sent, up to 200 characters
    size: int  # bytes
    sha256: str  # 64 lowercase hex characters
    uploaded_at: datetime  # UTC, set by the server
    format: FileFormat


class ImportColumnsOut(BaseModel):
    headers: list[str]  # the header row, as read
    code: str  # header chosen for each field
    name: str
    quantity: str
    price: str | None
    total: str | None
    source: Literal["profile", "detected", "form"]  # the screen asks to confirm unless "profile"
    value_confirmed: bool  # the admin decided what the value columns are


class ValueQuestionOut(BaseModel):
    """The value column may be per unit or the total sold, and the file does not say (decision 231)."""

    column: str  # the header, "Valor"
    code: str  # the example: the product where the two answers differ the most
    name: str
    quantity: Decimal  # 3 places
    value: Decimal  # 2 places, as the file has it
    example_as_unit: Decimal  # value x quantity
    revenue_as_unit: Decimal  # of the whole file, 2 places
    revenue_as_total: Decimal


class ImportRowOut(BaseModel):
    line: int  # row of the file, 1 = header, so the first product is 2
    code: str  # as the file has it ("001577")
    key: str  # normalized, the link key ("1577"), decision 20
    name: str
    quantity: Decimal  # > 0, 3 places
    unit_price: Decimal | None  # 2 places
    total: Decimal | None  # 2 places
    revenue: Decimal | None  # total, or unit_price x quantity; None when the file has neither
    unread_value: str | None  # the text of a value that is there and could not be read (decision 230)


class SkippedRowOut(BaseModel):
    line: int
    code: str
    name: str
    reason: SkipReason
    value: str | None  # the text of the quantity, when it is the reason
    ambiguous: bool  # INVALID_QUANTITY that could be two numbers


class PostingNoticeOut(BaseModel):
    posting_id: uuid.UUID
    code: str  # "VD-2026-004"
    confirmed_at: datetime
    reversed_at: datetime


class ImportOut(BaseModel):
    file: ImportedFileOut
    columns: ImportColumnsOut
    rows: list[ImportRowOut]  # file order
    skipped: list[SkippedRowOut]
    total_units: Decimal  # sum of the quantities of rows, 3 places
    total_revenue: Decimal | None  # sum of the revenues present; None when no row has one
    reversed_postings: list[PostingNoticeOut]  # the same file was posted and reversed (decision 23)
    value_question: ValueQuestionOut | None  # None = nothing to ask
