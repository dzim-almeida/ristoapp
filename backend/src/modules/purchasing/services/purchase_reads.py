"""Reads of the purchases (Purchasing 02 §6.1 and §6.7): list, detail, item options, the Pedidos derived
from the lines and the stock context of a draft line. Nothing is written or locked here."""

import re
import uuid
from collections import defaultdict
from datetime import UTC, datetime
from decimal import ROUND_HALF_UP, Decimal

from sqlalchemy.ext.asyncio import AsyncSession

from src.core.context import TenantContext
from src.modules.inventory.public import (
    BaseUnit,
    ItemKind,
    SupplierSummary,
    Unit,
    get_item_packages,
    get_item_supplier_links,
    get_last_purchases,
    get_stock_items,
    get_supplier_summaries,
    normalize_name,
    search_item_ids,
    to_display,
)
from src.modules.purchasing import errors
from src.modules.purchasing.constants import DEFAULT_TIMEZONE, format_code
from src.modules.purchasing.database import repository
from src.modules.purchasing.database.model import (
    Purchase,
    PurchaseDelivery,
    PurchaseItem,
    PurchaseItemStatus,
    PurchaseReceipt,
    PurchaseStatus,
    ReceiptStatus,
)
from src.modules.purchasing.schemas.purchases import (
    DeliveryOut,
    ItemRefOut,
    LineLastPurchaseOut,
    LineStockOut,
    ListPurchasesQuery,
    MissedDeliveryOut,
    MovementRefOut,
    OrderSupplierOut,
    PackageRefOut,
    PurchaseDisplayStatus,
    PurchaseItemOptionOut,
    PurchaseItemOptionsQuery,
    PurchaseItemOut,
    PurchaseListOut,
    PurchaseOut,
    PurchaseSourceListOut,
    PurchasesSummaryOut,
    ReceiptOut,
    SupplierOrderOut,
    SupplierOrderStatus,
    SupplierRefOut,
    VendorRefOut,
)
from src.modules.purchasing.services import periods, pricing, stock_projection
from src.modules.stock_count.public import get_item_consumption

CONSUMPTION_WINDOW_DAYS = 14  # decision 19: the consumption of the last 14 days of cycles, at least
ITEM_OPTIONS_LIMIT = 20
LIST_SUPPLIER_NAMES_MAX = 3
MONEY_PLACES = Decimal("0.01")
QUANTITY_PLACES = Decimal("0.001")
COVERAGE_PLACES = Decimal("0.1")
FACTOR_PLACES = Decimal("0.0001")
_ZERO = Decimal(0)


def _display_status(status: str) -> PurchaseDisplayStatus:
    """The stored status is the displayed one: no deadline, nothing computed on read (decision 13)."""
    return PurchaseDisplayStatus(status)


def _source_list(purchase: Purchase) -> PurchaseSourceListOut | None:
    """The origin of the purchase; the name is the copy made when it was created (Purchasing 11 §6.2)."""
    if purchase.source_list_name is None:
        return None
    return PurchaseSourceListOut(id=purchase.source_list_id, name=purchase.source_list_name)


def _money(value: Decimal) -> Decimal:
    return value.quantize(MONEY_PLACES, rounding=ROUND_HALF_UP)


def _package_out(package) -> PackageRefOut:
    return PackageRefOut(id=package.id, name=package.name, factor=package.factor.quantize(FACTOR_PLACES))


# --- receipts (Purchasing 04 §5.2) ---------------------------------------------------------------


class _Receipts:
    """The receipts and deliveries of a purchase, indexed for the output. Empty for a draft."""

    def __init__(self, receipts: list[PurchaseReceipt], deliveries: list[PurchaseDelivery]) -> None:
        self.receipts = receipts
        self.deliveries = deliveries
        self.delivery_by_id = {delivery.id: delivery for delivery in deliveries}
        self.by_item: dict[uuid.UUID, list[PurchaseReceipt]] = defaultdict(list)
        for receipt in receipts:
            self.by_item[receipt.purchase_item_id].append(receipt)

    def active_of(self, item_id: uuid.UUID) -> PurchaseReceipt | None:
        return next((r for r in self.by_item.get(item_id, []) if r.status == ReceiptStatus.ACTIVE.value), None)

    @property
    def active(self) -> list[PurchaseReceipt]:
        return [receipt for receipt in self.receipts if receipt.status == ReceiptStatus.ACTIVE.value]


def _receipt_out(receipt: PurchaseReceipt, line: PurchaseItem) -> ReceiptOut:
    unit = Unit(line.unit)
    return ReceiptOut(
        id=receipt.id,
        delivery_id=receipt.delivery_id,
        status=ReceiptStatus(receipt.status),
        movement=MovementRefOut(id=receipt.movement_id, code=receipt.movement_code),
        quantity=receipt.quantity.quantize(QUANTITY_PLACES),
        unit=Unit(receipt.input_unit) if receipt.input_unit is not None else None,
        package=(
            PackageRefOut(id=receipt.package_id, name=receipt.package_name, factor=receipt.package_factor.quantize(FACTOR_PLACES))
            if receipt.package_id is not None
            else None
        ),
        quantity_display=to_display(receipt.quantity_base, unit),
        total_value=receipt.total_value,
        unit_price=pricing.display_price(receipt.unit_cost, unit),
        supplier=(
            SupplierRefOut(id=receipt.supplier_id, name=line.supplier_name)
            if receipt.supplier_id is not None and line.supplier_name is not None
            else None
        ),
        received_at=receipt.received_at,
        received_by_name=receipt.received_by_name,
        created_at=receipt.created_at,
        reversed_at=receipt.reversed_at,
        reversed_by_name=receipt.reversed_by_name,
        reversal_reason=receipt.reversal_reason,
        reversal_movement=(
            MovementRefOut(id=receipt.reversal_movement_id, code=receipt.reversal_movement_code)
            if receipt.reversal_movement_id is not None
            else None
        ),
        replaces_receipt_id=receipt.replaces_receipt_id,
    )


# --- lines ---------------------------------------------------------------------------------------


def _line_out(line: PurchaseItem, *, context: "_DraftContext | None", receipts: _Receipts | None = None) -> PurchaseItemOut:
    unit = Unit(line.unit)
    own = receipts.by_item.get(line.id, []) if receipts is not None else []
    active = receipts.active_of(line.id) if receipts is not None else None
    quantity_display = to_display(line.quantity_base, unit)
    received_display = to_display(active.quantity_base, unit) if active is not None else None
    missed = receipts.delivery_by_id.get(line.missed_delivery_id) if receipts is not None and line.missed_delivery_id else None
    draft = context.of(line.item_id) if context is not None else None
    return PurchaseItemOut(
        id=line.id,
        position=line.position,
        item=ItemRefOut(
            id=line.item_id, name=line.item_name, sku=line.item_sku, unit=unit, base_unit=BaseUnit(line.base_unit)
        ),
        quantity=line.quantity.quantize(QUANTITY_PLACES),
        unit=Unit(line.input_unit) if line.input_unit is not None else None,
        package=(
            PackageRefOut(id=line.package_id, name=line.package_name, factor=line.package_factor.quantize(FACTOR_PLACES))
            if line.package_id is not None
            else None
        ),
        quantity_display=quantity_display,
        supplier=SupplierRefOut(id=line.supplier_id, name=line.supplier_name) if line.supplier_id is not None else None,
        reference_price=pricing.display_price(line.reference_price, unit),
        reference_source=line.reference_source,
        estimated_total=line.estimated_total,
        status=PurchaseItemStatus(line.status),
        cancelled_at=line.cancelled_at,
        cancelled_by_name=line.cancelled_by_name,
        cancel_reason=line.cancel_reason,
        category=draft.category if draft else None,
        stock=draft.stock if draft else None,
        last_purchase=draft.last_purchase if draft else None,
        packages=draft.packages if draft else None,
        receipt=_receipt_out(active, line) if active is not None else None,
        receipts=[_receipt_out(receipt, line) for receipt in own],
        received_quantity_display=received_display,
        difference_display=quantity_display - received_display if received_display is not None else None,
        missed_delivery=MissedDeliveryOut(id=missed.id, received_at=missed.received_at) if missed is not None else None,
    )


class _LineContext:
    __slots__ = ("category", "stock", "last_purchase", "packages")

    def __init__(self, category, stock, last_purchase, packages) -> None:
        self.category = category
        self.stock = stock
        self.last_purchase = last_purchase
        self.packages = packages


class _DraftContext:
    def __init__(self, contexts: dict[uuid.UUID, _LineContext]) -> None:
        self._contexts = contexts

    def of(self, item_id: uuid.UUID) -> _LineContext | None:
        return self._contexts.get(item_id)


async def build_draft_context(
    session: AsyncSession, ctx: TenantContext, lines: list[PurchaseItem], *, now: datetime | None = None
) -> _DraftContext:
    """What a draft line shows of the stock (Revision 2), in batch: category and balance, active packages,
    the last purchase and the projection from the consumption of the validated count cycles. Display
    unit of the item. Nothing is written or locked; a fixed number of queries for any number of lines."""
    now = now or datetime.now(UTC)
    item_ids = list({line.item_id for line in lines})
    if not item_ids:
        return _DraftContext({})
    stock = await get_stock_items(session, ctx, item_ids)
    packages = await get_item_packages(session, ctx, item_ids)
    last_purchases = await get_last_purchases(session, ctx, item_ids)
    consumption = await get_item_consumption(session, ctx, min_window_days=CONSUMPTION_WINDOW_DAYS, item_ids=item_ids)

    contexts: dict[uuid.UUID, _LineContext] = {}
    for item_id in item_ids:
        info = stock.get(item_id)
        if info is None:  # the item is gone from the stock reads: the line keeps its copy only
            continue
        unit = Unit(info.unit)
        projected = daily = coverage = None
        cycle = consumption.get(item_id)
        if cycle is not None:
            d = stock_projection.daily_consumption(cycle.consumed, cycle.days)
            p = stock_projection.projected_balance(info.balance, d, stock_projection.days_since(now, cycle.window_end))
            k = stock_projection.coverage_days(p, d)
            daily, projected = to_display(d, unit), to_display(p, unit)
            coverage = k.quantize(COVERAGE_PLACES, rounding=ROUND_HALF_UP) if k is not None else None
        last = last_purchases.get(item_id)
        contexts[item_id] = _LineContext(
            category=info.category,
            stock=LineStockOut(
                balance=to_display(info.balance, unit),
                projected_balance=projected,
                daily_consumption=daily,
                coverage_days=coverage,
            ),
            last_purchase=(
                LineLastPurchaseOut(unit_price=pricing.display_price(last.unit_cost, unit), date=last.received_at)
                if last is not None
                else None
            ),
            packages=[_package_out(package) for package in packages.get(item_id, []) if package.is_active],
        )
    return _DraftContext(contexts)


# --- the Pedidos ---------------------------------------------------------------------------------


def _order_status(lines: list[PurchaseItem]) -> SupplierOrderStatus:
    states = {line.status for line in lines}
    if states == {PurchaseItemStatus.CANCELLED.value}:
        return SupplierOrderStatus.CANCELLED
    if PurchaseItemStatus.PENDING.value in states:
        return SupplierOrderStatus.PARTIAL if PurchaseItemStatus.RECEIVED.value in states else SupplierOrderStatus.AWAITING
    return SupplierOrderStatus.DELIVERED


async def build_orders(
    session: AsyncSession, ctx: TenantContext, lines: list[PurchaseItem], receipts: _Receipts | None = None
) -> list[SupplierOrderOut]:
    """The Pedidos of a purchase that is not a draft (Revision 1): the lines grouped by supplier, "Sem
    fornecedor" last. The name is the copy of the line; the situation and the primary vendor are read now,
    in one batch."""
    groups: dict[uuid.UUID | None, list[PurchaseItem]] = defaultdict(list)
    for line in lines:
        groups[line.supplier_id].append(line)
    summaries: dict[uuid.UUID, SupplierSummary] = await get_supplier_summaries(
        session, ctx, [supplier_id for supplier_id in groups if supplier_id is not None]
    )
    orders: list[tuple[tuple, SupplierOrderOut]] = []
    for supplier_id, group in groups.items():
        group.sort(key=lambda line: line.position)
        supplier = None
        if supplier_id is not None:
            summary = summaries.get(supplier_id)
            vendor = (
                VendorRefOut(name=summary.primary_vendor_name, phone=summary.primary_vendor_phone)
                if summary is not None and summary.primary_vendor_name is not None
                else None
            )
            supplier = OrderSupplierOut(
                id=supplier_id,
                name=group[0].supplier_name,
                is_active=summary.is_active if summary is not None else False,
                primary_vendor=vendor,
            )
        group_ids = {line.id for line in group}
        active = [receipt for receipt in (receipts.active if receipts else []) if receipt.purchase_item_id in group_ids]
        deliveries = [
            DeliveryOut(
                id=delivery.id,
                received_at=delivery.received_at,
                received_by_name=delivery.received_by_name,
                created_at=delivery.created_at,
                received_count=sum(1 for receipt in active if receipt.delivery_id == delivery.id),
                received_total=_money(sum((receipt.total_value for receipt in active if receipt.delivery_id == delivery.id), _ZERO)),
            )
            for delivery in (receipts.deliveries if receipts else [])
            if delivery.supplier_id == supplier_id
        ]
        order = SupplierOrderOut(
            supplier=supplier,
            status=_order_status(group),
            item_ids=[line.id for line in group],
            items_count=len(group),
            pending_count=sum(1 for line in group if line.status == PurchaseItemStatus.PENDING.value),
            estimated_total=_money(sum((line.estimated_total for line in group if line.estimated_total is not None), _ZERO)),
            received_total=_money(sum((receipt.total_value for receipt in active), _ZERO)),
            deliveries=deliveries,
        )
        key = (1, "", str(supplier_id)) if supplier_id is None else (0, normalize_name(group[0].supplier_name), str(supplier_id))
        orders.append((key, order))
    return [order for _, order in sorted(orders, key=lambda pair: pair[0])]


# --- detail --------------------------------------------------------------------------------------


async def build_purchase_out(
    session: AsyncSession, ctx: TenantContext, purchase: Purchase, lines: list[PurchaseItem]
) -> PurchaseOut:
    is_draft = purchase.status == PurchaseStatus.DRAFT.value
    context = await build_draft_context(session, ctx, lines) if is_draft else None
    receipts = _Receipts([], []) if is_draft else _Receipts(
        await repository.get_receipts(session, company_id=ctx.company_id, purchase_id=purchase.id),
        await repository.get_deliveries(session, company_id=ctx.company_id, purchase_id=purchase.id),
    )
    orders = [] if is_draft else await build_orders(session, ctx, lines, receipts)
    estimated = (
        purchase.estimated_total
        if purchase.estimated_total is not None and not is_draft
        else _money(sum((line.estimated_total for line in lines if line.estimated_total is not None), _ZERO))
    )
    return PurchaseOut(
        id=purchase.id,
        code=format_code(purchase.code_number),
        name=purchase.name,
        description=purchase.description,
        status=_display_status(purchase.status),
        receiving=purchase.status == PurchaseStatus.PLACED.value
        and any(line.status == PurchaseItemStatus.RECEIVED.value for line in lines),
        created_at=purchase.created_at,
        created_by_name=purchase.created_by_name,
        updated_at=purchase.updated_at,
        placed_at=purchase.placed_at,
        placed_by_name=purchase.placed_by_name,
        completed_at=purchase.completed_at,
        cancelled_at=purchase.cancelled_at,
        cancelled_by_name=purchase.cancelled_by_name,
        cancel_reason=purchase.cancel_reason,
        estimated_total=_money(estimated),
        items_without_price=sum(1 for line in lines if line.reference_price is None),
        received_total=_money(sum((receipt.total_value for receipt in receipts.active), _ZERO)),
        active_receipts=len(receipts.active),
        items=[_line_out(line, context=context, receipts=receipts) for line in lines],
        orders=orders,
        source_list=_source_list(purchase),
    )


async def get_purchase_out(session: AsyncSession, ctx: TenantContext, purchase_id: uuid.UUID) -> PurchaseOut:
    purchase = await repository.get_purchase(session, company_id=ctx.company_id, purchase_id=purchase_id)
    if purchase is None:
        raise errors.purchase_not_found()
    lines = await repository.get_purchase_items(session, company_id=ctx.company_id, purchase_id=purchase.id)
    return await build_purchase_out(session, ctx, purchase, lines)


# --- list ----------------------------------------------------------------------------------------

_CODE = re.compile(r"^(?:cp-?)?(\d+)$", re.IGNORECASE)


def _search_terms(search: str | None) -> tuple[str | None, int | None]:
    """The normalized name and, when the search is a code (`CP-0042`, `0042` or `42`), the number."""
    if not search:
        return None, None
    match = _CODE.match(search.strip())
    return normalize_name(search), int(match.group(1)) if match else None


async def list_purchases(
    session: AsyncSession, ctx: TenantContext, query: ListPurchasesQuery
) -> tuple[list[PurchaseListOut], int]:
    name, code = _search_terms(query.search)
    start, end = periods.day_range(query.date_from, query.date_to, DEFAULT_TIMEZONE)
    purchases, total = await repository.list_purchases(
        session,
        company_id=ctx.company_id,
        status=query.status.value if query.status else None,
        search_name=name,
        code=code,
        offset=query.offset,
        limit=query.page_size,
        start=start,
        end=end,
        supplier_id=query.supplier_id,
    )
    aggregates = await repository.line_aggregates(
        session, company_id=ctx.company_id, purchase_ids=[purchase.id for purchase in purchases]
    )
    by_purchase = defaultdict(list)
    for row in aggregates:
        by_purchase[row.purchase_id].append(row)
    out = []
    for purchase in purchases:
        rows = by_purchase.get(purchase.id, [])
        suppliers = {row.supplier_id: row.supplier_name for row in rows if row.supplier_id is not None}
        names = sorted(suppliers.values(), key=normalize_name)[:LIST_SUPPLIER_NAMES_MAX]
        is_draft = purchase.status == PurchaseStatus.DRAFT.value
        estimated = (
            _money(sum((row.estimated_total for row in rows), _ZERO))
            if is_draft or purchase.estimated_total is None
            else purchase.estimated_total
        )
        out.append(
            PurchaseListOut(
                id=purchase.id,
                code=format_code(purchase.code_number),
                name=purchase.name,
                status=_display_status(purchase.status),
                receiving=purchase.status == PurchaseStatus.PLACED.value and any(row.received for row in rows),
                created_at=purchase.created_at,
                created_by_name=purchase.created_by_name,
                updated_at=purchase.updated_at,
                placed_at=purchase.placed_at,
                completed_at=purchase.completed_at,
                cancelled_at=purchase.cancelled_at,
                estimated_total=estimated,
                items_count=sum(row.lines for row in rows),
                supplier_names=names,
                suppliers_count=len(suppliers),
                source_list=_source_list(purchase),
            )
        )
    return out, total


# --- cards ---------------------------------------------------------------------------------------


async def get_summary(
    session: AsyncSession, ctx: TenantContext, *, now: datetime | None = None
) -> PurchasesSummaryOut:
    """The cards of the Visão Geral: `now` read once, the local month, one aggregate query (Purchasing 12 §6.3)."""
    month, start, end = periods.month_range(now or datetime.now(UTC), DEFAULT_TIMEZONE)
    counts = await repository.summary_counts(session, company_id=ctx.company_id, month_start=start, month_end=end)
    return PurchasesSummaryOut(
        month=month,
        placed_count=counts.placed_count,
        purchased_total=_money(Decimal(counts.purchased_total)),
        awaiting_receipt_count=counts.awaiting_receipt_count,
        draft_count=counts.draft_count,
    )


# --- item options --------------------------------------------------------------------------------


async def list_item_options(
    session: AsyncSession, ctx: TenantContext, query: PurchaseItemOptionsQuery
) -> list[PurchaseItemOptionOut]:
    """Raw, active items whose name contains the search, by name, 20 at most (P-03), each with the active
    packages, the suggested supplier and the reference prices (decision 11). A fixed number of queries."""
    ids = await search_item_ids(session, ctx, query.search)
    stock = await get_stock_items(session, ctx, list(ids))
    chosen = sorted(
        (info for info in stock.values() if info.kind == ItemKind.RAW and info.is_active),
        key=lambda info: (normalize_name(info.name), str(info.id)),
    )[:ITEM_OPTIONS_LIMIT]
    chosen_ids = [info.id for info in chosen]
    packages = await get_item_packages(session, ctx, chosen_ids)
    links = await get_item_supplier_links(session, ctx, chosen_ids)
    last_purchases = await get_last_purchases(session, ctx, chosen_ids)
    options = []
    for info in chosen:
        unit = Unit(info.unit)
        last = last_purchases.get(info.id)
        suggestion = pricing.suggest_supplier(links.get(info.id, []), last)
        link, source = suggestion if suggestion is not None else (None, None)
        reference = pricing.reference_price(link, last)
        options.append(
            PurchaseItemOptionOut(
                item=ItemRefOut(id=info.id, name=info.name, sku=info.sku, unit=unit, base_unit=BaseUnit(info.base_unit)),
                category=info.category,
                balance=to_display(info.balance, unit),
                packages=[_package_out(package) for package in packages.get(info.id, []) if package.is_active],
                suggested_supplier=(
                    SupplierRefOut(id=link.supplier_id, name=link.supplier_name) if link is not None else None
                ),
                suggested_supplier_source=source,
                reference_price=pricing.display_price(reference[0], unit) if reference is not None else None,
                reference_source=reference[1] if reference is not None else None,
                last_purchase_price=pricing.display_price(last.unit_cost, unit) if last is not None else None,
            )
        )
    return options
