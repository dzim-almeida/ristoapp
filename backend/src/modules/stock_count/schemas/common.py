"""Types shared by the stock count schemas."""

import uuid
from typing import Annotated

from pydantic import AfterValidator, BaseModel, StringConstraints

from src.modules.stock_count.constants import NAME_MAX_LENGTH


def _blank_to_none(value: str | None) -> str | None:
    return value or None


# Free-text search of the lists (api-contract §4.3): trimmed, blank becomes None
SearchText = Annotated[
    Annotated[str, StringConstraints(strip_whitespace=True, max_length=NAME_MAX_LENGTH)] | None,
    AfterValidator(_blank_to_none),
]


class RefOut(BaseModel):
    """A reference to another record: id and name."""

    id: uuid.UUID
    name: str


class CodeRefOut(BaseModel):
    """A reference to an execution: id and CT-NNNN code."""

    id: uuid.UUID
    code: str
