"""Schemas of the price analysis of a completed purchase (Purchasing 13 §5). Everything here is read from
the copies the purchase keeps (T-02): the reference frozen on "Feito" and the active receipts."""

import uuid
from datetime import datetime
from decimal import Decimal
from enum import StrEnum

from pydantic import BaseModel

from src.modules.purchasing.database.model import ReferenceSource
from src.modules.purchasing.schemas.purchases import ItemRefOut, SupplierRefOut


class AnalysisLineStatus(StrEnum):
    RECEIVED = "received"  # has an active receipt: compared (or without a reference)
    CANCELLED = "cancelled"  # reversed or never came: out of the totals (decision 16, Q-07)


class PriceAnalysisLineOut(BaseModel):
    purchase_item_id: uuid.UUID
    position: int
    item: ItemRefOut  # copy of the purchase (T-02)
    supplier: SupplierRefOut | None  # the line's supplier (the Pedido); None = "Sem fornecedor"
    status: AnalysisLineStatus
    cancel_reason: str | None
    ordered_quantity_display: Decimal  # 3 places, display unit of the item
    received_quantity_display: Decimal | None  # of the active receipt; None when cancelled
    received_at: datetime | None  # date of the delivery of the active receipt
    received_without_supplier: bool  # the line had a supplier and the receipt went without one
    corrected: bool  # the active receipt replaced another (decision 17): the value is the corrected one
    reference_price: Decimal | None  # R$ per display unit, 4 places: frozen on "Feito"
    reference_source: ReferenceSource | None
    paid_unit_price: Decimal | None  # R$ per display unit, 4 places, of the active receipt
    unit_difference: Decimal | None  # paid - reference, per display unit, 4 places; > 0 paid more
    unit_difference_percent: Decimal | None  # 1 place, informative only (A-02)
    estimated_total: Decimal | None  # the line's estimate frozen at "Feito"; None without reference; kept when cancelled
    estimated_for_received: Decimal | None  # reference x received quantity, R$ 2 places
    paid_total: Decimal | None  # R$ 2 places
    price_impact: Decimal | None  # paid_total - estimated_for_received, R$ 2 places; > 0 cost more


class PriceAnalysisTotalsOut(BaseModel):
    estimated_total: Decimal  # R$ 2 places: the frozen total (every line with a reference)
    paid_total: Decimal  # R$ 2 places: sum of the active receipts
    difference: Decimal  # paid_total - estimated_total (price, quantity and lines that did not come)
    compared_estimated: Decimal  # sum of estimated_for_received of the compared lines
    compared_paid: Decimal  # sum of paid_total of the compared lines
    price_impact: Decimal  # compared_paid - compared_estimated: the effect of the price alone
    price_impact_percent: Decimal | None  # 1 place, informative; None when compared_estimated is 0
    # What is left of `difference` once the price is taken out (Revision 1):
    # difference = price_impact + quantity_effect + without_reference_paid - not_received_estimated
    quantity_effect: Decimal  # compared_estimated - sum of the frozen estimate of the compared lines
    without_reference_paid: Decimal  # sum of paid_total of the received lines without a reference
    not_received_estimated: Decimal  # sum of the frozen estimate of the cancelled lines


class PriceAnalysisOrderOut(PriceAnalysisTotalsOut):
    """The same totals for one Pedido (the lines of one supplier, "Sem fornecedor" last)."""

    supplier: SupplierRefOut | None


class PriceAnalysisOut(BaseModel):
    purchase_id: uuid.UUID
    code: str  # "CP-0042"
    name: str
    placed_at: datetime
    completed_at: datetime
    totals: PriceAnalysisTotalsOut
    items_count: int
    compared_count: int  # received with a reference
    without_reference_count: int  # received without a reference price: shown, not compared
    cancelled_count: int
    corrected_count: int
    orders: list[PriceAnalysisOrderOut]
    items: list[PriceAnalysisLineOut]  # by position
