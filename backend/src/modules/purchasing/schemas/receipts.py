"""Requests of the receipts (Purchasing 04 §5.1): the delivery of a Pedido, the cancel of a receipt, the
correction of its value and "Concluir compra". The outputs (`ReceiptOut`, `DeliveryOut`...) live with the
purchase they are part of, in `schemas/purchases.py`."""

import uuid
from decimal import Decimal
from typing import Annotated, Self

from pydantic import AwareDatetime, BaseModel, BeforeValidator, ConfigDict, Field, StringConstraints, model_validator

from src.core.validators import DecimalText
from src.core.validators.password import PASSWORD_MAX_LENGTH
from src.modules.inventory.public import Unit
from src.modules.purchasing.constants import PURCHASE_ITEMS_MAX, REASON_MAX_LENGTH, REASON_MIN_LENGTH
from src.modules.purchasing.schemas.purchases import WHOLE_QUANTITY_UNITS, blank_to_none, field_error, strip_text

ReceiptQuantity = Annotated[Decimal, DecimalText, Field(gt=0, le=Decimal("999999.999"), decimal_places=3)]
Money = Annotated[Decimal, DecimalText, Field(gt=0, le=Decimal("99999999.99"), decimal_places=2)]
Reason = Annotated[
    str, BeforeValidator(strip_text), StringConstraints(min_length=REASON_MIN_LENGTH, max_length=REASON_MAX_LENGTH)
]
Notes = Annotated[Annotated[str, StringConstraints(max_length=500)] | None, BeforeValidator(blank_to_none)]
# As typed, never stripped: it is the password; repr=False keeps it out of reprs and logs
Password = Annotated[str, StringConstraints(min_length=1, max_length=PASSWORD_MAX_LENGTH), Field(repr=False)]


def _check_unit_or_package(title: str, quantity: Decimal, unit: Unit | None, package_id: uuid.UUID | None, prefix: tuple[str | int, ...]) -> None:
    """The rules of the inventory Entrada (PurchaseRequest), repeated so the error carries this route's field."""
    if unit is not None and package_id is not None:
        raise field_error(title, (*prefix, "package_id"), "Informe a unidade ou a embalagem, não as duas.", str(package_id))
    if unit is None and package_id is None:
        raise field_error(title, (*prefix, "unit"), "Informe a unidade ou a embalagem.", None)
    if unit is not None:
        if unit in WHOLE_QUANTITY_UNITS and quantity != quantity.to_integral_value():
            raise field_error(
                title, (*prefix, "quantity"), "Em g e ml, informe a quantidade sem casas decimais.", str(quantity)
            )
    elif quantity != quantity.to_integral_value():
        raise field_error(
            title, (*prefix, "quantity"), "Informe a quantidade de embalagens sem casas decimais.", str(quantity)
        )


class DeliveredItem(BaseModel):
    """A line that arrived. The rules of the inventory Entrada, so that the error comes out with this
    route's field names; the inventory checks again with the item locked."""

    model_config = ConfigDict(extra="forbid")

    purchase_item_id: uuid.UUID
    quantity: ReceiptQuantity  # > 0, 3 places; whole in g/ml and in packages; may differ from the ordered one
    unit: Unit | None = None
    package_id: uuid.UUID | None = None  # exactly one of unit and package_id; may differ from the purchase line
    total_value: Money  # R$ paid for the line (the only form of price the screen asks, decision 15)

    @model_validator(mode="after")
    def unit_or_package(self) -> Self:
        _check_unit_or_package(type(self).__name__, self.quantity, self.unit, self.package_id, ())
        return self


class ReceiveDeliveryRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    supplier_id: uuid.UUID | None = None  # the Pedido that arrived; null = "Sem fornecedor"
    received: list[DeliveredItem] = Field(default_factory=list)  # the lines that came
    missed: list[uuid.UUID] = Field(default_factory=list)  # purchase_item_id of the lines "Não veio": stay pending
    received_at: AwareDatetime | None = None  # when it arrived; default now; never in the future
    notes: Notes = None  # <= 500, goes to every Entrada of the delivery
    # Q4 B: receive without the supplier of the Pedido (unlinked or inactivated after the purchase, or the goods
    # came from elsewhere). Every Entrada of the delivery has no supplier and no price changes
    without_supplier: bool = False

    @model_validator(mode="after")
    def each_line_once(self) -> Self:
        ids = [each.purchase_item_id for each in self.received] + list(self.missed)
        if len(ids) != len(set(ids)):
            raise field_error(type(self).__name__, ("missed",), "Cada insumo entra uma vez só na entrega.", None)
        if len(ids) > PURCHASE_ITEMS_MAX:
            raise field_error(type(self).__name__, ("received",), "Entrega com insumos demais.", None)
        return self


class CancelReceiptRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    reason: Reason  # 10 to 500 after strip (decision 16)
    password: Password


class CorrectReceiptRequest(BaseModel):
    """The fields of DeliveredItem (the line is in the path), plus the reason and the password."""

    model_config = ConfigDict(extra="forbid")

    quantity: ReceiptQuantity
    unit: Unit | None = None
    package_id: uuid.UUID | None = None
    total_value: Money
    received_at: AwareDatetime | None = None  # default: the one of the receipt being corrected (the delivery stays coherent)
    notes: Notes = None
    without_supplier: bool = False
    reason: Reason  # decision 17
    password: Password

    @model_validator(mode="after")
    def unit_or_package(self) -> Self:
        _check_unit_or_package(type(self).__name__, self.quantity, self.unit, self.package_id, ())
        return self


class ClosePurchaseRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    reason: Reason  # 10 to 500 after strip: copied to every cancelled line
