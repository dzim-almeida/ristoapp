"""Price analysis of a completed purchase (Purchasing 13 §6): the reference frozen on "Feito" against the
value of the active receipt of each line. Reads only the copies of the purchase (T-02): three queries, whatever
the number of lines; nothing is written or locked."""

import uuid
from collections import defaultdict
from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal

from sqlalchemy.ext.asyncio import AsyncSession

from src.core.context import TenantContext
from src.modules.inventory.public import BaseUnit, Unit, factor_to_base, normalize_name, to_display
from src.modules.purchasing import errors
from src.modules.purchasing.constants import format_code
from src.modules.purchasing.database import repository
from src.modules.purchasing.database.model import PurchaseItem, PurchaseReceipt, PurchaseStatus, ReceiptStatus
from src.modules.purchasing.schemas.price_analysis import (
    AnalysisLineStatus,
    PriceAnalysisLineOut,
    PriceAnalysisOrderOut,
    PriceAnalysisOut,
    PriceAnalysisTotalsOut,
)
from src.modules.purchasing.schemas.purchases import ItemRefOut, SupplierRefOut
from src.modules.purchasing.services import pricing

_ZERO = Decimal(0)
MONEY = Decimal("0.01")
UNIT_PRICE = Decimal("0.0001")
PERCENT = Decimal("0.1")


def _round(value: Decimal, places: Decimal) -> Decimal:
    return value.quantize(places, rounding=ROUND_HALF_UP)


@dataclass(frozen=True, slots=True)
class _Row:
    """A line with the values the totals add (R$, 2 places)."""

    out: PriceAnalysisLineOut
    supplier_id: uuid.UUID | None
    frozen: Decimal | None  # the estimate frozen at "Feito"
    compared: bool
    paid: Decimal | None  # active receipt, any received line
    estimated_for_received: Decimal | None


def _row(line: PurchaseItem, receipt: PurchaseReceipt | None, corrected: bool) -> _Row:
    unit = Unit(line.unit)
    ref = line.reference_price
    item = ItemRefOut(id=line.item_id, name=line.item_name, sku=line.item_sku, unit=unit, base_unit=BaseUnit(line.base_unit))
    fields = dict(
        purchase_item_id=line.id,
        position=line.position,
        item=item,
        supplier=SupplierRefOut(id=line.supplier_id, name=line.supplier_name) if line.supplier_id is not None else None,
        ordered_quantity_display=to_display(line.quantity_base, unit),
        reference_price=pricing.display_price(ref, unit),
        reference_source=line.reference_source,
        estimated_total=line.estimated_total,
    )
    if receipt is None:  # reversed, or never came: out of the totals (Q-07)
        out = PriceAnalysisLineOut(
            **fields, status=AnalysisLineStatus.CANCELLED, cancel_reason=line.cancel_reason, received_quantity_display=None,
            received_at=None, received_without_supplier=False, corrected=False, paid_unit_price=None, unit_difference=None,
            unit_difference_percent=None, estimated_for_received=None, paid_total=None, price_impact=None,
        )  # fmt: skip
        return _Row(out, line.supplier_id, line.estimated_total, False, None, None)

    common = dict(
        **fields, status=AnalysisLineStatus.RECEIVED, cancel_reason=None,
        received_quantity_display=to_display(receipt.quantity_base, unit), received_at=receipt.received_at,
        received_without_supplier=line.supplier_id is not None and receipt.supplier_id is None, corrected=corrected,
        paid_unit_price=pricing.display_price(receipt.unit_cost, unit), paid_total=receipt.total_value,
    )  # fmt: skip
    if ref is None:  # shown, not compared (D5)
        out = PriceAnalysisLineOut(**common, unit_difference=None, unit_difference_percent=None, estimated_for_received=None, price_impact=None)
        return _Row(out, line.supplier_id, None, False, receipt.total_value, None)

    estimated = _round(ref * receipt.quantity_base, MONEY)
    difference = receipt.unit_cost - ref
    out = PriceAnalysisLineOut(
        **common,
        unit_difference=_round(difference * factor_to_base(unit), UNIT_PRICE),
        unit_difference_percent=_round(difference / ref * 100, PERCENT) if ref != 0 else None,
        estimated_for_received=estimated,
        price_impact=receipt.total_value - estimated,
    )
    return _Row(out, line.supplier_id, line.estimated_total, True, receipt.total_value, estimated)


def _totals(rows: list[_Row], estimated_total: Decimal) -> dict:
    """The totals of a set of lines (the purchase or one Pedido); every part is a sum of 2-place values, so
    `difference = price_impact + quantity_effect + without_reference_paid - not_received_estimated` is exact."""
    compared = [row for row in rows if row.compared]
    paid = sum((row.paid for row in rows if row.paid is not None), _ZERO)
    compared_estimated = sum((row.estimated_for_received for row in compared), _ZERO)
    compared_paid = sum((row.paid for row in compared), _ZERO)
    price_impact = compared_paid - compared_estimated
    money = lambda value: _round(Decimal(value), MONEY)  # noqa: E731 - sums of 2-place values: shown with 2 places
    return dict(
        estimated_total=money(estimated_total),
        paid_total=money(paid),
        difference=money(paid - estimated_total),
        compared_estimated=money(compared_estimated),
        compared_paid=money(compared_paid),
        price_impact=money(price_impact),
        price_impact_percent=_round(price_impact / compared_estimated * 100, PERCENT) if compared_estimated != 0 else None,
        quantity_effect=money(compared_estimated - sum((row.frozen for row in compared), _ZERO)),
        without_reference_paid=money(sum((row.paid for row in rows if row.paid is not None and not row.compared), _ZERO)),
        not_received_estimated=money(
            sum((row.frozen for row in rows if row.out.status == AnalysisLineStatus.CANCELLED and row.frozen is not None), _ZERO)
        ),
    )


async def get_price_analysis(session: AsyncSession, ctx: TenantContext, purchase_id: uuid.UUID) -> PriceAnalysisOut:
    purchase = await repository.get_purchase(session, company_id=ctx.company_id, purchase_id=purchase_id)
    if purchase is None:
        raise errors.purchase_not_found()
    if purchase.status != PurchaseStatus.COMPLETED.value:
        raise errors.purchase_not_completed()
    lines = await repository.get_purchase_items(session, company_id=ctx.company_id, purchase_id=purchase.id)
    receipts = await repository.get_receipts(session, company_id=ctx.company_id, purchase_id=purchase.id)
    active = {each.purchase_item_id: each for each in receipts if each.status == ReceiptStatus.ACTIVE.value}

    rows = [
        _row(line, active.get(line.id), corrected=line.id in active and active[line.id].replaces_receipt_id is not None)
        for line in lines
    ]
    groups: dict[uuid.UUID | None, list[_Row]] = defaultdict(list)
    for row in rows:
        groups[row.supplier_id].append(row)
    orders = []
    for supplier_id, group in groups.items():
        supplier = next((row.out.supplier for row in group if row.out.supplier is not None), None)
        estimated = sum((row.out.estimated_total for row in group if row.out.estimated_total is not None), _ZERO)
        key = (1, "", "") if supplier_id is None else (0, normalize_name(supplier.name), str(supplier_id))
        orders.append((key, PriceAnalysisOrderOut(supplier=supplier, **_totals(group, estimated))))
    return PriceAnalysisOut(
        purchase_id=purchase.id,
        code=format_code(purchase.code_number),
        name=purchase.name,
        placed_at=purchase.placed_at,
        completed_at=purchase.completed_at,
        totals=PriceAnalysisTotalsOut(**_totals(rows, purchase.estimated_total)),
        items_count=len(rows),
        compared_count=sum(1 for row in rows if row.compared),
        without_reference_count=sum(1 for row in rows if row.out.status == AnalysisLineStatus.RECEIVED and not row.compared),
        cancelled_count=sum(1 for row in rows if row.out.status == AnalysisLineStatus.CANCELLED),
        corrected_count=sum(1 for row in rows if row.out.corrected),
        orders=[order for _, order in sorted(orders, key=lambda pair: pair[0])],
        items=[row.out for row in rows],
    )
