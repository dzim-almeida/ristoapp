"""DTOs of the change of the unit of an item (Inventory 63 §4 and §5). Validation messages are shown to the
end user (422 error.details), hence PT-BR."""

import uuid
from decimal import Decimal
from typing import Annotated, Self

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

from src.core.validators import DecimalText
from src.core.validators.password import PASSWORD_MAX_LENGTH
from src.modules.inventory.constants import UNIT_CHANGE_RECIPES_MAX
from src.modules.inventory.schemas.items import ItemOut, Quantity, Unit, UnitQuantity, field_error

# --- requests --------------------------------------------------------------------------------------


class UnitChangePreviewIn(BaseModel):
    """The new unit and what the person says about it: how much the stock is worth, or, without stock, how
    much one new unit is worth in the old one."""

    model_config = ConfigDict(extra="forbid")

    unit: Unit
    new_quantity: Annotated[Decimal, DecimalText, Field(gt=0, le=Decimal("999999.999"), decimal_places=3)] | None = None
    equivalent: UnitQuantity | None = None

    @model_validator(mode="after")
    def one_of_the_two(self) -> Self:
        if (self.new_quantity is None) == (self.equivalent is None):
            raise ValueError("Informe quanto o estoque vale na unidade nova ou a equivalência de uma unidade.")
        return self


class RecipeQuantityIn(BaseModel):
    """The quantity of a recipe that the person corrected: gross, in the new base unit."""

    model_config = ConfigDict(extra="forbid")

    recipe_id: uuid.UUID
    quantity: Quantity


class UnitChangeIn(UnitChangePreviewIn):
    review_token: Annotated[str, StringConstraints(min_length=1, max_length=64)]
    recipes: Annotated[list[RecipeQuantityIn], Field(max_length=UNIT_CHANGE_RECIPES_MAX)] = []
    # As typed (never stripped: it is the password); repr=False keeps it out of reprs and logs
    password: Annotated[str, StringConstraints(min_length=1, max_length=PASSWORD_MAX_LENGTH)] = Field(repr=False)

    @model_validator(mode="after")
    def recipes_once(self) -> Self:
        ids = [row.recipe_id for row in self.recipes]
        if len(ids) != len(set(ids)):
            raise field_error(type(self).__name__, ("recipes",), "Cada ficha pode aparecer uma vez só.", None)
        return self


# --- answers ---------------------------------------------------------------------------------------


class _FromContract(BaseModel):
    """Built from the dataclasses of services/replacement.py."""

    model_config = ConfigDict(from_attributes=True)


class UnitChangeItemOut(BaseModel):
    id: uuid.UUID
    name: str
    unit: Unit
    stock: Decimal  # display unit
    average_cost: Decimal | None  # R$ per display unit, 4 places
    stock_value: Decimal


class UnitChangeNewItemOut(BaseModel):
    name: str
    unit: Unit
    stock: Decimal
    average_cost: Decimal | None
    stock_value: Decimal
    min_stock: Decimal | None
    max_stock: Decimal | None


class UnitChangeConversionOut(BaseModel):
    """1 `new_unit` is worth `equivalent_quantity` of `equivalent_unit`."""

    new_unit: Unit
    equivalent_quantity: Decimal
    equivalent_unit: Unit
    is_exact: bool


class UnitChangeSupplierOut(BaseModel):
    name: str
    old_price: Decimal | None  # R$ per display unit, 4 places
    new_price: Decimal | None


class UnitChangeRecipeOut(_FromContract):
    recipe_id: uuid.UUID
    code: str
    name: str
    is_active: bool
    old_quantity: Decimal
    old_unit: Unit
    new_quantity: Decimal
    new_unit: Unit
    old_line_cost: Decimal | None
    new_line_cost: Decimal | None
    deviation_percent: Decimal | None
    is_zero: bool


class UnitChangeMovedOut(BaseModel):
    """How many documents pass to the new item, besides the recipes."""

    purchases: int = 0
    purchase_lists: int = 0
    count_groups: int = 0
    open_counts: int = 0
    production_orders: int = 0


class UnitChangeBlockOut(_FromContract):
    code: str
    message: str


class UnitChangePreviewOut(BaseModel):
    review_token: str | None  # null while something blocks the change
    item: UnitChangeItemOut
    new_item: UnitChangeNewItemOut
    conversion: UnitChangeConversionOut
    old_item_name: str
    lost_packages: list[str]
    suppliers: list[UnitChangeSupplierOut]
    recipes: list[UnitChangeRecipeOut]
    moved: UnitChangeMovedOut
    blocks: list[UnitChangeBlockOut]


class UnitChangedOut(BaseModel):
    old_item_id: uuid.UUID
    item: ItemOut
