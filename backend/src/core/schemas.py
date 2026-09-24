from typing import Generic, Optional, TypeVar
from pydantic import BaseModel

# Declaração da variável genérica para o Pydantic
T = TypeVar("T")


class ResponseMeta(BaseModel):
    page: int
    per_page: int
    total_items: int
    total_pages: int


class BaseResponse(BaseModel, Generic[T]):
    success: bool = True
    data: Optional[T] = None
    message: Optional[str] = None
    meta: Optional[ResponseMeta] = None