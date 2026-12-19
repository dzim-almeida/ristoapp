"""Schemas of the purchases (Purchasing 02 §5). A schema never imports another module's schemas: the
helpers (strip, blank to None, field errors) are local; units and DecimalText come from the contracts."""

import uuid
from datetime import date, datetime
from decimal import Decimal
from enum import StrEnum
from typing import Annotated, Self

from pydantic import (
    AwareDatetime,
    BaseModel,
    BeforeValidator,
    ConfigDict,
    Field,
    StringConstraints,
    ValidationError,
    model_validator,
)
from pydantic_core import InitErrorDetails, PydanticCustomError

from src.core.schemas import PaginationParams
from src.core.validators import DecimalText
from src.modules.inventory.public import BaseUnit, Unit
from src.modules.purchasing.constants import (
    PURCHASE_DESCRIPTION_MAX_LENGTH,
    PURCHASE_ITEMS_MAX,
    PURCHASE_NAME_MAX_LENGTH,
    PURCHASE_NAME_MIN_LENGTH,
    REASON_MAX_LENGTH,
    REASON_MIN_LENGTH,
)
from src.modules.purchasing.database.model import PurchaseItemStatus, ReceiptStatus, ReferenceSource

# g and ml are base units: whole numbers keep every balance exact in kg and L (inventory decision 22)
WHOLE_QUANTITY_UNITS = frozenset({Unit.G, Unit.ML})
SEARCH_MAX_LENGTH = 120


def strip_text(value: object) -> object:
    """Trim a required text; the length rules count what is left."""
    return value.strip() if isinstance(value, str) else value


def blank_to_none(value: object) -> object:
    """A blank optional text is no text."""
    if isinstance(value, str):
        value = value.strip()
        return value or None
    return value


def field_error(title: str, loc: tuple[str | int, ...], message: str, value: object) -> ValidationError:
    """422 attached to a field of the body, for rules that compare two fields."""
    return ValidationError.from_exception_data(
        title, [InitErrorDetails(type=PydanticCustomError("value_error", message), loc=loc, input=value)]
    )


class PurchaseDisplayStatus(StrEnum):
    """Decision 12; no "expired" in Onda 2 (decision 13 corrected, Q3′ A)."""

    DRAFT = "draft"
    PLACED = "placed"
    COMPLETED = "completed"
    CANCELLED = "cancelled"


class SuggestionSource(StrEnum):
    LAST_PURCHASE = "last_purchase"  # supplier of the last purchase, still linked and active
    LOWEST_PRICE = "lowest_price"  # no usable history: the active link with the lowest price
    ONLY_LINK = "only_link"  # a single active link, without a price


PurchaseName = Annotated[
    str,
    BeforeValidator(strip_text),
    StringConstraints(min_length=PURCHASE_NAME_MIN_LENGTH, max_length=PURCHASE_NAME_MAX_LENGTH),
]
# The constraints sit on the str branch: an explicit null must reach the union as None
PurchaseDescription = Annotated[str, StringConstraints(max_length=PURCHASE_DESCRIPTION_MAX_LENGTH)]
PurchaseQuantity = Annotated[Decimal, DecimalText, Field(gt=0, le=Decimal("999999.999"), decimal_places=3)]
CancelReason = Annotated[
    str, BeforeValidator(strip_text), StringConstraints(min_length=REASON_MIN_LENGTH, max_length=REASON_MAX_LENGTH)
]
SearchText = Annotated[
    Annotated[str, StringConstraints(max_length=SEARCH_MAX_LENGTH)] | None, BeforeValidator(blank_to_none)
]


class PurchaseItemRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    item_id: uuid.UUID
    quantity: PurchaseQuantity
    unit: Unit | None = None
    package_id: uuid.UUID | None = None  # exactly one of unit and package_id
    supplier_id: uuid.UUID | None = None  # optional (V2 §12); linked and active (decision 10)

    @model_validator(mode="after")
    def unit_or_package(self) -> Self:
        title = type(self).__name__
        if self.unit is not None and self.package_id is not None:
            raise field_error(
                title, ("package_id",), "Informe a unidade ou a embalagem, não as duas.", str(self.package_id)
            )
        if self.unit is None and self.package_id is None:
            raise field_error(title, ("unit",), "Informe a unidade ou a embalagem.", None)
        if self.unit is not None:
            if self.unit in WHOLE_QUANTITY_UNITS and self.quantity != self.quantity.to_integral_value():
                raise field_error(
                    title, ("quantity",), "Em g e ml, informe a quantidade sem casas decimais.", str(self.quantity)
                )
        elif self.quantity != self.quantity.to_integral_value():
            raise field_error(
                title, ("quantity",), "Informe a quantidade de embalagens sem casas decimais.", str(self.quantity)
            )
        return self


def _each_item_once(title: str, items: list[PurchaseItemRequest]) -> None:
    seen: set[uuid.UUID] = set()
    for item in items:
        if item.item_id in seen:
            raise field_error(title, ("items",), "Cada insumo entra uma vez só na compra.", str(item.item_id))
        seen.add(item.item_id)


class CreatePurchaseRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: PurchaseName
    description: Annotated[PurchaseDescription | None, BeforeValidator(blank_to_none)] = None
    items: list[PurchaseItemRequest] = Field(default_factory=list, max_length=PURCHASE_ITEMS_MAX)
    source_list_id: uuid.UUID | None = None  # the list "Fazer compra" came from; set only here (Purchasing 11)

    @model_validator(mode="after")
    def items_once(self) -> Self:
        _each_item_once(type(self).__name__, self.items)
        return self


class UpdatePurchaseRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    expected_updated_at: AwareDatetime
    name: PurchaseName | None = None  # explicit null -> 422
    description: Annotated[PurchaseDescription | None, BeforeValidator(blank_to_none)] = None  # explicit null clears
    items: Annotated[list[PurchaseItemRequest] | None, Field(max_length=PURCHASE_ITEMS_MAX)] = None  # full list

    @model_validator(mode="after")
    def no_null_name_or_items(self) -> Self:
        title = type(self).__name__
        for name in ("name", "items"):
            if name in self.model_fields_set and getattr(self, name) is None:
                raise field_error(title, (name,), "Este campo não pode ser nulo.", None)
        if self.items is not None:
            _each_item_once(title, self.items)
        return self


class ConfirmPurchaseRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    expected_updated_at: AwareDatetime


class CancelPurchaseRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    reason: CancelReason


class ListPurchasesQuery(PaginationParams):
    model_config = ConfigDict(extra="forbid")

    status: PurchaseDisplayStatus | None = None
    search: SearchText = None  # <= 120; blank -> None
    date_from: date | None = None  # local day (America/Sao_Paulo), inclusive (Purchasing 12)
    date_to: date | None = None  # local day, inclusive
    supplier_id: uuid.UUID | None = None  # purchases with a line of this supplier

    @model_validator(mode="after")
    def period_in_order(self) -> Self:
        if self.date_from is not None and self.date_to is not None and self.date_to < self.date_from:
            raise field_error(
                type(self).__name__, ("date_to",), "A data final não pode ser anterior à inicial.", str(self.date_to)
            )
        return self


class PurchasesSummaryOut(BaseModel):
    """The cards of the Visão Geral (Purchasing 12 §5.2)."""

    month: date  # first day of the current month, local
    placed_count: int  # placed or completed in the month; cancelled out
    purchased_total: Decimal  # R$, 2 places: active receipts delivered in the month (Q3 A)
    awaiting_receipt_count: int  # placed purchases, any month
    draft_count: int  # drafts, any month


class PurchaseItemOptionsQuery(BaseModel):
    model_config = ConfigDict(extra="forbid")

    search: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=SEARCH_MAX_LENGTH)]


# --- out ---------------------------------------------------------------------------------------


class ItemRefOut(BaseModel):
    id: uuid.UUID
    name: str
    sku: str | None
    unit: Unit  # display unit
    base_unit: BaseUnit


class PackageRefOut(BaseModel):
    id: uuid.UUID
    name: str
    factor: Decimal  # base units per package, 4 places


class SupplierRefOut(BaseModel):
    id: uuid.UUID
    name: str


class VendorRefOut(BaseModel):
    name: str
    phone: str  # digits only, as VendorOut of the Inventory 52; the screen formats it


class OrderSupplierOut(SupplierRefOut):
    """The supplier of a Pedido, with what the screen shows under the name."""

    is_active: bool  # now, not the copy: the receiving offers "receive without supplier" when it is not usable
    primary_vendor: VendorRefOut | None  # null without vendors


class MovementRefOut(BaseModel):
    id: uuid.UUID
    code: str  # "MV-..."


class ReceiptOut(BaseModel):
    id: uuid.UUID
    delivery_id: uuid.UUID  # the delivery it belongs to (Revision 1)
    status: ReceiptStatus
    movement: MovementRefOut  # the Entrada
    quantity: Decimal  # as typed, 3 places
    unit: Unit | None
    package: PackageRefOut | None
    quantity_display: Decimal  # display unit of the item, 3 places
    total_value: Decimal  # R$ paid, 2 places
    unit_price: Decimal  # R$ per display unit, 4 places
    supplier: SupplierRefOut | None  # null when received without supplier
    received_at: datetime
    received_by_name: str
    created_at: datetime
    reversed_at: datetime | None
    reversed_by_name: str | None
    reversal_reason: str | None
    reversal_movement: MovementRefOut | None
    replaces_receipt_id: uuid.UUID | None  # a correction points to the receipt it replaced (decision 17)


class DeliveryOut(BaseModel):
    """One delivery of a Pedido: "Entrega de 18/12/2026 às 14:40 por Marina Lopes · 2 insumos" (Revision 1)."""

    id: uuid.UUID
    received_at: datetime
    received_by_name: str
    created_at: datetime
    received_count: int  # lines with an active receipt in this delivery
    received_total: Decimal  # R$, 2 places: sum of the active receipts


class MissedDeliveryOut(BaseModel):
    id: uuid.UUID
    received_at: datetime  # "não veio na entrega de 18/12"


class SupplierOrderStatus(StrEnum):
    """Derived, never stored (Revision 1, §6.7a)."""

    AWAITING = "awaiting"  # "Aguardando": nothing received yet
    PARTIAL = "partial"  # something received and something still pending
    DELIVERED = "delivered"  # "Entregue": nothing pending, something received
    CANCELLED = "cancelled"  # every line cancelled


class SupplierOrderOut(BaseModel):
    """A Pedido: the lines of one supplier inside the Compra (supplier null = "Sem fornecedor")."""

    supplier: OrderSupplierOut | None
    status: SupplierOrderStatus
    item_ids: list[uuid.UUID]  # ids of PurchaseItemOut, by position
    items_count: int
    pending_count: int
    estimated_total: Decimal  # sum of the lines' estimated_total, 2 places; lines without a price are out
    received_total: Decimal  # sum of the active receipts of the Pedido, 2 places (a cancelled line is out, Q-07)
    deliveries: list[DeliveryOut]  # oldest first; one whose receipts were all reversed shows received_count=0


class LineStockOut(BaseModel):
    """What the draft line shows about the stock (Revision 2); display unit of the item."""

    balance: Decimal  # 3 places; the raw balance (old between counts, ADR-002)
    projected_balance: Decimal | None  # 3 places; None without a consumption base
    daily_consumption: Decimal | None  # display unit per day, 3 places; None without a consumption base
    coverage_days: Decimal | None  # 1 place; None without a consumption base or with no consumption (d <= 0)


class LineLastPurchaseOut(BaseModel):
    unit_price: Decimal  # R$ per display unit, 4 places (as reference_price)
    date: datetime  # received_at of the latest Entrada not reversed


class PurchaseItemOut(BaseModel):
    id: uuid.UUID
    position: int
    item: ItemRefOut  # copy of the purchase (T-02)
    quantity: Decimal  # as typed, 3 places
    unit: Unit | None
    package: PackageRefOut | None
    quantity_display: Decimal  # in the display unit of the item, 3 places
    supplier: SupplierRefOut | None
    reference_price: Decimal | None  # R$ per display unit, 4 places (decision 11)
    reference_source: ReferenceSource | None
    estimated_total: Decimal | None  # R$, 2 places
    status: PurchaseItemStatus
    cancelled_at: datetime | None
    cancelled_by_name: str | None
    cancel_reason: str | None
    # Revision 2: only on a DRAFT line; None on Feita, Concluída and Cancelada (frozen copy, decision 10)
    category: str | None  # the group name without a category, as StockItemInfo.category
    stock: LineStockOut | None
    last_purchase: LineLastPurchaseOut | None  # None for an item never bought, even on a draft
    packages: list[PackageRefOut] | None  # active ones, by name
    # Purchasing 04: the receipts of the line
    receipt: ReceiptOut | None  # the active one
    receipts: list[ReceiptOut]  # every receipt of the line, oldest first: the correction trail
    received_quantity_display: Decimal | None  # of the active receipt, display unit
    difference_display: Decimal | None  # ordered - received, display unit; > 0 = less than ordered (Q-03)
    missed_delivery: MissedDeliveryOut | None  # pending line that did not come in a delivery


class PurchaseSourceListOut(BaseModel):
    """The list a purchase came from (Purchasing 11)."""

    id: uuid.UUID | None  # None once the list was deleted
    name: str  # copy of the name when the purchase was created


class PurchaseOut(BaseModel):
    id: uuid.UUID
    code: str  # "CP-0042"
    name: str
    description: str | None
    status: PurchaseDisplayStatus
    receiving: bool  # "Recebendo": placed with an item received (decision 12)
    created_at: datetime
    created_by_name: str
    updated_at: datetime  # the token of PATCH and confirm
    placed_at: datetime | None
    placed_by_name: str | None
    completed_at: datetime | None
    cancelled_at: datetime | None
    cancelled_by_name: str | None
    cancel_reason: str | None
    estimated_total: Decimal  # 2 places; draft: sum of the lines now; placed on: frozen (P-05)
    items_without_price: int  # lines without a reference price (not in the total)
    received_total: Decimal  # sum of the active receipts, 2 places (a cancelled line is out, Q-07)
    active_receipts: int  # the screen enables "Cancelar compra" only with zero
    items: list[PurchaseItemOut]  # by position
    orders: list[SupplierOrderOut]  # the Pedidos (Revision 1); [] on a draft
    source_list: PurchaseSourceListOut | None  # None when the purchase did not come from a list


class PurchaseListOut(BaseModel):
    id: uuid.UUID
    code: str
    name: str
    status: PurchaseDisplayStatus
    receiving: bool
    created_at: datetime
    created_by_name: str
    updated_at: datetime  # drafts: "atualizado em", to find the forgotten ones
    placed_at: datetime | None
    completed_at: datetime | None
    cancelled_at: datetime | None
    estimated_total: Decimal
    items_count: int
    supplier_names: list[str]  # distinct, by name, at most 3
    suppliers_count: int  # distinct suppliers of the lines
    source_list: PurchaseSourceListOut | None


class OptionLastPurchaseOut(BaseModel):
    """The last Entrada of an item as the search shows it: the same three numbers of a list item."""

    quantity_display: Decimal  # display unit, 3 places
    unit_price: Decimal  # R$ per display unit, 4 places
    date: datetime  # received_at of the latest Entrada not reversed


class PurchaseItemOptionOut(BaseModel):
    item: ItemRefOut
    category: str  # the group name without a category, as StockItemInfo.category
    balance: Decimal  # display unit, 3 places (the raw balance: old between counts, ADR-002)
    packages: list[PackageRefOut]  # active ones, by name
    suggested_supplier: SupplierRefOut | None  # decision 11
    suggested_supplier_source: SuggestionSource | None
    reference_price: Decimal | None  # of the suggested supplier (or the last purchase), per display unit
    reference_source: ReferenceSource | None
    last_purchase_price: Decimal | None  # per display unit: the fallback when the line has no supplier price
    last_purchase: OptionLastPurchaseOut | None  # None for an item never bought: what the line shows as "Última compra"
    # The projection of LineStockOut, so a line picked here shows its daily use and forecast before it is saved
    projected_balance: Decimal | None  # 3 places; None without a consumption base
    daily_consumption: Decimal | None  # display unit per day, 3 places; None without a consumption base
    coverage_days: Decimal | None  # 1 place; None without a consumption base or with no consumption
