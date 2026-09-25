"""Generic response envelopes shared by every module (Spec CORE-01)."""

from collections.abc import Sequence
from math import ceil
from typing import Literal, Self

from pydantic import BaseModel, Field


class ErrorDetail(BaseModel):
    field: str | None
    message: str


class ErrorBody(BaseModel):
    code: str
    message: str
    field: str | None = None
    details: list[ErrorDetail] = Field(default_factory=list)


class ErrorResponse(BaseModel):
    success: Literal[False] = False
    error: ErrorBody


class SuccessResponse[T](BaseModel):
    success: Literal[True] = True
    data: T


class PaginationParams(BaseModel):
    page: int = Field(1, ge=1)
    page_size: int = Field(20, ge=1, le=100)

    @property
    def offset(self) -> int:
        return (self.page - 1) * self.page_size


class PaginationMeta(BaseModel):
    page: int
    page_size: int
    total_items: int
    total_pages: int


class PaginatedResponse[T](BaseModel):
    success: Literal[True] = True
    data: list[T]
    meta: PaginationMeta

    @classmethod
    def build(cls, items: Sequence[T], total_items: int, params: PaginationParams) -> Self:
        return cls(
            data=list(items),
            meta=PaginationMeta(
                page=params.page,
                page_size=params.page_size,
                total_items=total_items,
                total_pages=ceil(total_items / params.page_size),
            ),
        )
