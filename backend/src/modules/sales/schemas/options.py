"""Bodies of the manual entry search (Sales 04 §5)."""

import uuid
from typing import Annotated

from pydantic import BaseModel, ConfigDict, StringConstraints

from src.modules.inventory.public import Unit
from src.modules.sales.constants import OPTIONS_SEARCH_MAX_LENGTH


class ProductOptionsQuery(BaseModel):
    model_config = ConfigDict(extra="forbid")

    search: Annotated[str, StringConstraints(strip_whitespace=True, max_length=OPTIONS_SEARCH_MAX_LENGTH)] = ""


class RecipeOptionOut(BaseModel):
    id: uuid.UUID
    code: str
    name: str
    category: str  # "REC-014 · Pizzas" on the screen (revision 3)


class ItemOptionOut(BaseModel):
    id: uuid.UUID
    name: str
    sku: str | None
    category: str
    unit: Unit
    is_resale: bool


class ProductOptionsOut(BaseModel):
    recipes: list[RecipeOptionOut]  # active final dishes
    resale_items: list[ItemOptionOut]  # active raw items marked as resale
    unmarked_items: list[ItemOptionOut]  # active raw items not marked: "Marcar como revenda e adicionar"
