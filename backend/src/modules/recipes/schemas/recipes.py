"""Bodies and responses of the recipe routes (Tech-spec 03 §4, §5). Messages of the rules
are shown to the end user (422 error.details), hence PT-BR."""

import uuid
from datetime import datetime
from decimal import Decimal
from enum import StrEnum
from typing import Annotated, Literal, Self

from pydantic import (
    BaseModel,
    BeforeValidator,
    ConfigDict,
    Field,
    StrictBool,
    StringConstraints,
    ValidationError,
    field_validator,
    model_validator,
)
from pydantic_core import InitErrorDetails, PydanticCustomError

from src.core.schemas import PaginationParams
from src.core.validators import DecimalText
from src.modules.inventory.public import (
    ItemKind,
    ShelfLifeOut,
    ShelfLifeUnit,
    StockLevel,
    Unit,
    check_shelf_life_hours,
    clean_name,
    to_hours,
)
from src.modules.recipes.constants import (
    FINAL_DISH_YIELD_QUANTITY,
    FINAL_DISH_YIELD_UNIT,
    DESCRIPTION_MAX_LENGTH,
    ITEMS_PER_RECIPE_MAX,
    RECIPE_NAME_MAX_LENGTH,
    RECIPE_SEARCH_MAX_LENGTH,
    SERVING_CONTAINER_MAX_LENGTH,
    SHELF_LIVES_PER_RECIPE_MAX,
    STEP_TEXT_MAX_LENGTH,
    STEPS_PER_RECIPE_MAX,
)
from src.modules.recipes.costing import Health, MarginBand
from src.modules.recipes.database.model import RecipeType

Quantity3 = Annotated[Decimal, DecimalText, Field(gt=0, le=Decimal("999999.999"), decimal_places=3)]
StockQuantity = Annotated[Decimal, DecimalText, Field(ge=0, le=Decimal("999999.999"), decimal_places=3)]
LineFactor = Annotated[Decimal, DecimalText, Field(ge=1, le=Decimal("99.99"), decimal_places=2)]
Money = Annotated[Decimal, DecimalText, Field(ge=0, le=Decimal("99999999.99"), decimal_places=2)]
Price = Annotated[Decimal, DecimalText, Field(gt=0, le=Decimal("99999999.99"), decimal_places=2)]
Markup = Annotated[Decimal, DecimalText, Field(gt=0, le=Decimal("999.99"), decimal_places=2)]
Portions = Annotated[int, Field(ge=1, le=9999)]
PrepTime = Annotated[int, Field(ge=0, le=5999)] | None  # minutes (decision 39)
ControlUnit = Literal[Unit.KG, Unit.L, Unit.UN]

# Cleaned before the length check, as the item name (a sub-recipe gives its name to an item)
RecipeName = Annotated[
    str, BeforeValidator(clean_name), StringConstraints(min_length=2, max_length=RECIPE_NAME_MAX_LENGTH)
]


def blank_to_none(value: object) -> object:
    """Trim an optional text; an empty one means "not informed"."""
    if isinstance(value, str):
        return value.strip() or None
    return value


def _step_text(value: object) -> object:
    if isinstance(value, str):
        value = value.strip()
        if not value:
            raise ValueError("O passo não pode ficar vazio.")
    return value


# The constraint only on the text branch: with None in the union it would break on null
ServingContainerText = Annotated[
    Annotated[str, StringConstraints(max_length=SERVING_CONTAINER_MAX_LENGTH)] | None,
    BeforeValidator(blank_to_none),
]
DescriptionText = Annotated[
    Annotated[str, StringConstraints(max_length=DESCRIPTION_MAX_LENGTH)] | None,
    BeforeValidator(blank_to_none),
]
StepText = Annotated[str, BeforeValidator(_step_text), StringConstraints(max_length=STEP_TEXT_MAX_LENGTH)]
Steps = Annotated[list[StepText], Field(max_length=STEPS_PER_RECIPE_MAX)]


def field_error(title: str, loc: tuple[str | int, ...], message: str, value: object) -> ValidationError:
    """422 attached to a field of the body, for rules that compare two fields."""
    return ValidationError.from_exception_data(
        title,
        [InitErrorDetails(type=PydanticCustomError("value_error", message), loc=loc, input=value)],
    )


def _check_items(items: list) -> list:
    if not items:
        raise ValueError("Inclua ao menos um insumo na composição.")
    if len(items) > ITEMS_PER_RECIPE_MAX:
        raise ValueError(f"A composição aceita no máximo {ITEMS_PER_RECIPE_MAX} insumos.")
    return items


# --- requests ---------------------------------------------------------------------------------


class LineRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    inventory_item_id: uuid.UUID
    unit: Unit
    gross_quantity: Quantity3
    net_quantity: Quantity3 | None = None
    correction_factor: LineFactor | None = None

    @model_validator(mode="after")
    def net_or_factor(self) -> Self:
        title = type(self).__name__
        if (self.net_quantity is None) == (self.correction_factor is None):
            raise field_error(
                title, ("net_quantity",), "Informe a quantidade líquida ou o fator de correção.", None
            )
        if self.net_quantity is not None and self.net_quantity > self.gross_quantity:
            raise field_error(
                title,
                ("net_quantity",),
                "A quantidade líquida não pode ser maior que a bruta.",
                str(self.net_quantity),
            )
        return self


Lines = Annotated[list[LineRequest], BeforeValidator(_check_items)]


class ShelfLifeLineRequest(BaseModel):
    """One conservation mode of a sub-recipe and how long it lasts in it (production decision 53)."""

    model_config = ConfigDict(extra="forbid")

    conservation_mode_id: uuid.UUID
    value: Annotated[int, Field(ge=1, strict=True)]
    unit: ShelfLifeUnit  # "hours" · "days"

    @model_validator(mode="after")
    def within_limit(self) -> Self:
        check_shelf_life_hours(self.hours)  # 1 hour to 365 days
        return self

    @property
    def hours(self) -> int:
        return to_hours(self.value, self.unit)


# Whole list, by position: the first is the default at completion (decision 53)
ShelfLives = Annotated[list[ShelfLifeLineRequest], Field(min_length=1, max_length=SHELF_LIVES_PER_RECIPE_MAX)]


class CreateFinalDishRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    recipe_type: Literal["final_dish"]
    name: RecipeName
    category_id: uuid.UUID
    serving_container: ServingContainerText = None
    # Always 1 un (Tech-spec 13): optional, and any other value is refused by the service
    yield_quantity: Quantity3 = FINAL_DISH_YIELD_QUANTITY
    yield_unit: Unit = Unit(FINAL_DISH_YIELD_UNIT)
    portions: Portions
    prep_time_minutes: PrepTime = None
    description: DescriptionText = None
    items: Lines
    steps: Steps = []
    labor_cost: Money = Decimal("0.00")
    additional_costs: Money = Decimal("0.00")
    other_fees: Money = Decimal("0.00")
    markup: Markup
    menu_price: Price


class CreateSubRecipeRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    recipe_type: Literal["sub_recipe"]
    name: RecipeName
    category_id: uuid.UUID
    control_unit: ControlUnit
    yield_quantity: Quantity3
    portions: Portions
    prep_time_minutes: PrepTime = None
    description: DescriptionText = None
    items: Lines
    steps: Steps = []
    labor_cost: Money = Decimal("0.00")
    losses_cost: Money = Decimal("0.00")
    min_stock: StockQuantity
    max_stock: StockQuantity
    initial_stock: StockQuantity = Decimal("0")
    # Required by the service with SHELF_LIFE_REQUIRED (decision 56); an empty list is a 422 here
    shelf_lives: ShelfLives | None = None

    @model_validator(mode="after")
    def stock_range(self) -> Self:
        if self.min_stock is not None and self.max_stock is not None and self.max_stock <= self.min_stock:
            raise field_error(
                type(self).__name__,
                ("max_stock",),
                "O estoque máximo deve ser maior que o mínimo.",
                str(self.max_stock),
            )
        return self


class ImportSubRecipeRequest(CreateSubRecipeRequest):
    """A spreadsheet can leave the stock limits for later (import decision 11)."""

    min_stock: StockQuantity | None = None
    max_stock: StockQuantity | None = None


CreateRecipeRequest = Annotated[CreateFinalDishRequest | CreateSubRecipeRequest, Field(discriminator="recipe_type")]

# Fields that only one type of recipe has (decisions 3 and 22)
FINAL_DISH_ONLY = ("serving_container", "yield_unit", "additional_costs", "other_fees", "markup", "menu_price")
SUB_RECIPE_ONLY = ("losses_cost", "shelf_lives")
_NULLABLE = frozenset({"serving_container", "description", "prep_time_minutes"})


class UpdateRecipeRequest(BaseModel):
    """Partial: only the sent keys change. The type, the unit of control and the stock are
    not editable here (decisions 6 and 8): they are refused as unknown fields."""

    model_config = ConfigDict(extra="forbid")

    name: RecipeName | None = None
    category_id: uuid.UUID | None = None
    serving_container: ServingContainerText = None
    yield_quantity: Quantity3 | None = None
    yield_unit: Unit | None = None
    portions: Portions | None = None
    prep_time_minutes: PrepTime = None
    description: DescriptionText = None
    items: Lines | None = None
    steps: Steps | None = None
    labor_cost: Money | None = None
    additional_costs: Money | None = None
    other_fees: Money | None = None
    losses_cost: Money | None = None
    markup: Markup | None = None
    menu_price: Price | None = None
    shelf_lives: ShelfLives | None = None  # whole list; sub-recipe only (Tech-spec 10 D2)

    @model_validator(mode="after")
    def required_not_null(self) -> Self:
        for field in self.model_fields_set - _NULLABLE:
            if getattr(self, field) is None:
                raise field_error(type(self).__name__, (field,), "Este campo não pode ficar vazio.", None)
        return self


class UpdateRecipeStatusRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    is_active: StrictBool  # the screen always sends a boolean


class CostingLineRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    inventory_item_id: uuid.UUID
    unit: Unit
    gross_quantity: Quantity3


class RecipeCostingRequest(BaseModel):
    """Everything optional but the type: the screen asks while the operator types (D1)."""

    model_config = ConfigDict(extra="forbid")

    recipe_type: RecipeType
    items: Annotated[list[CostingLineRequest], Field(max_length=ITEMS_PER_RECIPE_MAX)] = []
    portions: Portions | None = None
    yield_quantity: Quantity3 | None = None
    control_unit: ControlUnit | None = None
    labor_cost: Money | None = None
    additional_costs: Money | None = None
    other_fees: Money | None = None
    losses_cost: Money | None = None
    markup: Markup | None = None
    menu_price: Price | None = None


# --- responses --------------------------------------------------------------------------------


class RecipeCategoryRefOut(BaseModel):
    id: uuid.UUID
    name: str
    is_active: bool


class RecipeItemRefOut(BaseModel):
    """The item of a sub-recipe."""

    id: uuid.UUID
    unit: Unit
    is_active: bool


class RecipeLineItemCookOut(BaseModel):
    """An ingredient as the cook sees it: no stock information (count decision 137). A field
    about the stock goes to RecipeLineItemOut, never here."""

    id: uuid.UUID
    name: str
    kind: ItemKind
    unit: Unit
    is_active: bool
    sub_recipe_id: uuid.UUID | None


class RecipeLineItemOut(RecipeLineItemCookOut):
    stock_level: StockLevel


class RecipeLineCookOut(BaseModel):
    id: uuid.UUID
    position: int
    inventory_item: RecipeLineItemCookOut
    unit: Unit
    gross_quantity: Decimal
    net_quantity: Decimal
    correction_factor: Decimal
    cost: Decimal | None  # null for cooks (decision 31)
    missing_cost: bool


class RecipeLineOut(RecipeLineCookOut):
    inventory_item: RecipeLineItemOut


class RecipeStepOut(BaseModel):
    position: int
    text: str


class FinalDishFinancialsOut(BaseModel):
    """Every value may be null in the preview, when its input is missing (§4.8)."""

    ingredients_cost: Decimal
    cost_per_portion: Decimal | None
    labor_cost: Decimal
    additional_costs: Decimal
    other_fees: Decimal
    consolidated_cost: Decimal
    consolidated_cost_per_portion: Decimal | None
    markup: Decimal | None
    suggested_price: Decimal | None
    menu_price: Decimal | None
    profit: Decimal | None
    margin_percent: Decimal | None
    margin_band: MarginBand | None
    cmv_percent: Decimal | None
    health: Health | None


class SubRecipeFinancialsOut(BaseModel):
    ingredients_cost: Decimal
    cost_per_portion: Decimal | None
    ingredients_cost_per_unit: Decimal | None  # 4 places
    labor_cost: Decimal
    losses_cost: Decimal
    consolidated_cost: Decimal
    cost_per_unit: Decimal | None  # 4 places
    cost_per_dose: Decimal | None


class ShelfLifeLineOut(BaseModel):
    conservation_mode_id: uuid.UUID
    name: str  # current name of the mode
    temperature_range: str
    is_active: bool  # the mode may have been inactivated after
    shelf_life: ShelfLifeOut  # value, unit, hours
    max_shelf_life: ShelfLifeOut | None  # ceiling of the mode now ("Teto do modo")


class RecipeCookOut(BaseModel):
    """The recipe a cook and the operational device read (count decisions 122 and 137)."""

    id: uuid.UUID
    code: str
    recipe_type: RecipeType
    name: str
    category: RecipeCategoryRefOut
    is_active: bool
    serving_container: str | None
    description: str | None
    yield_quantity: Decimal
    yield_unit: Unit
    portions: int
    prep_time_minutes: int | None
    inventory_item: RecipeItemRefOut | None
    items: list[RecipeLineCookOut]
    steps: list[RecipeStepOut]
    shelf_lives: list[ShelfLifeLineOut]  # by position; empty on a final dish and on an old sub-recipe
    missing_cost: bool
    financials: FinalDishFinancialsOut | SubRecipeFinancialsOut | None  # null for cooks
    created_at: datetime
    updated_at: datetime


class RecipeOut(RecipeCookOut):
    items: list[RecipeLineOut]


class CostingLineOut(BaseModel):
    inventory_item_id: uuid.UUID
    cost: Decimal | None  # null: unknown item or a unit of another kind, out of the sum
    missing_cost: bool
    sub_recipe_id: uuid.UUID | None


class RecipeCostingOut(BaseModel):
    items: list[CostingLineOut]
    ingredients_cost: Decimal
    financials: FinalDishFinancialsOut | SubRecipeFinancialsOut


class RecipeUsageOut(BaseModel):
    id: uuid.UUID
    code: str
    name: str
    recipe_type: RecipeType


class RecipeUsagesOut(BaseModel):
    total: int
    recipes: list[RecipeUsageOut]


# --- a dish saved with more than 1 portion (Tech-spec 28) --------------------------------------


class SingleDishMode(StrEnum):
    DIVIDE = "divide"  # quantities are of N dishes
    KEEP = "keep"  # quantities are already of 1 dish


class SingleDishRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    mode: SingleDishMode
    portions: Annotated[int, Field(ge=2, le=9999)]  # what the person saw on the screen
    merge_other_fees: StrictBool = False


class SingleDishLineOut(BaseModel):
    name: str
    unit_before: Unit
    gross_before: Decimal
    unit_after: Unit
    gross_after: Decimal


class SingleDishValuesOut(BaseModel):
    labor_cost: Decimal
    additional_costs: Decimal
    other_fees: Decimal
    cost_per_dish: Decimal  # consolidated cost per portion


class SingleDishPreviewOut(BaseModel):
    portions: int
    items: list[SingleDishLineOut]  # by position
    before: SingleDishValuesOut
    after: SingleDishValuesOut


# --- list, summary and by item (Tech-spec 04) -------------------------------------------------


class RecipeStatusFilter(StrEnum):
    ACTIVE = "active"
    INACTIVE = "inactive"


class HealthFilter(StrEnum):
    """The health bands plus the dishes that have none because a cost is missing."""

    PROFITABLE = "profitable"
    BALANCED = "balanced"
    ALERT = "alert"
    INCOMPLETE = "incomplete"


class ListRecipesQuery(PaginationParams):
    """Filters of GET /recipes (decision 27). FastAPI takes a single query model, so it
    carries the page too."""

    model_config = ConfigDict(extra="forbid")

    search: Annotated[
        str | None, StringConstraints(strip_whitespace=True, max_length=RECIPE_SEARCH_MAX_LENGTH)
    ] = None
    category_id: uuid.UUID | None = None
    recipe_type: RecipeType | None = None
    status: RecipeStatusFilter | None = None
    health: HealthFilter | None = None

    @field_validator("search")
    @classmethod
    def blank_to_none(cls, value: str | None) -> str | None:
        return value or None


class RecipesSummaryQuery(BaseModel):
    """The cards of the whole company (decision 32), optionally of one type: the tab of the
    screen (Tech-spec 20 Revision 1)."""

    model_config = ConfigDict(extra="forbid")

    recipe_type: RecipeType | None = None


class RecipeListShelfLifeOut(BaseModel):
    name: str  # conservation mode
    shelf_life: ShelfLifeOut


class RecipeListOut(BaseModel):
    id: uuid.UUID
    code: str
    name: str
    recipe_type: RecipeType
    category: RecipeCategoryRefOut
    is_active: bool
    cost_per_portion: Decimal | None  # ingredients per portion (decision 18); per dose on a sub-recipe
    menu_price: Decimal | None
    cmv_percent: Decimal | None
    health: Health | None
    missing_cost: bool
    has_shelf_life: bool | None  # null for a final dish; false shows "Sem validade" (decision 56)
    consolidated_cost: Decimal | None  # the whole recipe, every cost; null for cooks
    yield_quantity: Decimal
    yield_unit: Unit
    cost_per_unit: Decimal | None  # sub-recipe only, consolidated / yield, 4 places; null for cooks
    shelf_lives: list[RecipeListShelfLifeOut] | None  # by position, the first is the default; null on a dish


class RecipeTypeCountsOut(BaseModel):
    final_dish: int
    sub_recipe: int


class RecipesSummaryOut(BaseModel):
    total_recipes: int  # active recipes of the type asked (or all)
    average_cmv_percent: Decimal | None
    average_profit: Decimal | None
    without_shelf_life: int | None  # active sub-recipes without a shelf life; null for final dishes
    incomplete_cost: int | None  # active recipes of the type with a missing cost; null for cooks
    counts: RecipeTypeCountsOut  # active and inactive, both types always (the tabs)


class RecipeRefOut(BaseModel):
    id: uuid.UUID
    code: str
    name: str
    is_active: bool


class RecipeByItemOut(BaseModel):
    recipe: RecipeRefOut
    unit: Unit  # the unit of control of the sub-recipe
    cost_per_unit: Decimal | None  # theoretical cost per that unit, 4 places; null for cooks
