"""Reads of the purchase lists (Purchasing 10 §6.7): detail and page, with the supplier shown, the last
purchase, the reference price and the problem of each item. Nothing is written or locked here.

The list is a template, not a frozen copy: every item is read now from the stock. A fixed number of queries
for any number of items or lists (cases 44 and 63)."""

import uuid
from collections import defaultdict
from dataclasses import dataclass
from datetime import UTC, date, datetime
from decimal import Decimal

from sqlalchemy.ext.asyncio import AsyncSession

from src.core.context import TenantContext
from src.modules.inventory.public import (
    BaseUnit,
    ItemKind,
    ItemSupplierLink,
    LastPurchase,
    StockItemInfo,
    SupplierSummary,
    Unit,
    get_item_packages,
    get_item_supplier_links,
    get_last_purchases,
    get_stock_items,
    get_supplier_summaries,
    normalize_name,
    to_display,
)
from src.modules.purchasing import errors
from src.modules.purchasing.constants import format_code
from src.modules.purchasing.database import repository
from src.modules.purchasing.database.model import PurchaseList, PurchaseListItem, PurchaseListStatus, ReferenceSource
from src.modules.purchasing.schemas.purchase_lists import (
    ListPurchaseListsQuery,
    PurchaseListDetailOut,
    PurchaseListItemOut,
    PurchaseListLastOrderOut,
    PurchaseListLastPurchaseOut,
    PurchaseListLineProblem,
    PurchaseListRowOut,
)
from src.modules.purchasing.schemas.purchases import (
    ItemRefOut,
    LineStockOut,
    OrderSupplierOut,
    PackageRefOut,
    PurchaseDisplayStatus,
    SuggestionSource,
    VendorRefOut,
)
from src.modules.purchasing.services import pricing
from src.modules.purchasing.services.line_stock import read_line_stocks
from src.modules.purchasing.services.purchase_list_calendar import local_today, next_dates

SUPPLIER_NAMES_MAX = 3
QUANTITY_PLACES = Decimal("0.001")
FACTOR_PLACES = Decimal("0.0001")


@dataclass(frozen=True, slots=True)
class _Shown:
    """What an item of a list shows today: the supplier, the price and the problem (D6)."""

    info: StockItemInfo
    supplier: SupplierSummary | None  # the supplier shown, even when it is unavailable now
    supplier_id: uuid.UUID | None
    supplier_name: str | None
    source: SuggestionSource | None
    reference: tuple[Decimal, ReferenceSource] | None  # per base unit
    last: LastPurchase | None
    problem: PurchaseListLineProblem | None


async def _resolve(
    session: AsyncSession, ctx: TenantContext, item_ids: list[uuid.UUID]
) -> dict[uuid.UUID, _Shown]:
    """The shown supplier, price and problem of each item, with the batch reads of the inventory (the
    packages are read by the detail only: the page does not show them)."""
    stock = await get_stock_items(session, ctx, item_ids)
    links = await get_item_supplier_links(session, ctx, item_ids)
    last_purchases = await get_last_purchases(session, ctx, item_ids)
    chosen: dict[uuid.UUID, tuple[uuid.UUID | None, SuggestionSource | None, ItemSupplierLink | None]] = {}
    for item_id in item_ids:
        last = last_purchases.get(item_id)
        item_links = links.get(item_id, [])
        if last is not None and last.supplier_id is not None:  # D6.1: the last supplier, even when unavailable
            link = next((each for each in item_links if each.supplier_id == last.supplier_id), None)
            chosen[item_id] = (last.supplier_id, SuggestionSource.LAST_PURCHASE, link)
            continue
        suggestion = pricing.suggest_supplier(item_links, None)  # D6.2: the cheapest active link
        if suggestion is not None:
            link, source = suggestion
            chosen[item_id] = (link.supplier_id, source, link)
        else:
            chosen[item_id] = (None, None, None)
    summaries = await get_supplier_summaries(
        session, ctx, list({supplier_id for supplier_id, _, _ in chosen.values() if supplier_id is not None})
    )

    shown: dict[uuid.UUID, _Shown] = {}
    for item_id in item_ids:
        info = stock.get(item_id)
        if info is None:  # the foreign key keeps the item: only a failed read lands here
            continue
        supplier_id, source, link = chosen[item_id]
        summary = summaries.get(supplier_id) if supplier_id is not None else None
        usable = link if link is not None and link.supplier_is_active else None
        last = last_purchases.get(item_id)
        if info.kind != ItemKind.RAW or not info.is_active:
            problem = PurchaseListLineProblem.ITEM_INACTIVE
        elif supplier_id is not None and usable is None:
            problem = PurchaseListLineProblem.SUPPLIER_UNAVAILABLE
        else:
            problem = None
        shown[item_id] = _Shown(
            info=info,
            supplier=summary,
            supplier_id=supplier_id,
            supplier_name=summary.name if summary is not None else (link.supplier_name if link is not None else None),
            source=source,
            reference=pricing.reference_price(usable, last),  # D6.3: the link price only while it is usable
            last=last,
            problem=problem,
        )
    return shown


def _supplier_out(shown: _Shown) -> OrderSupplierOut | None:
    if shown.supplier_id is None or shown.supplier_name is None:
        return None
    summary = shown.supplier
    vendor = (
        VendorRefOut(name=summary.primary_vendor_name, phone=summary.primary_vendor_phone)
        if summary is not None and summary.primary_vendor_name is not None
        else None
    )
    return OrderSupplierOut(
        id=shown.supplier_id,
        name=shown.supplier_name,
        is_active=summary.is_active if summary is not None else False,
        primary_vendor=vendor,
    )


def _item_out(row: PurchaseListItem, shown: _Shown, packages: list, stock: LineStockOut) -> PurchaseListItemOut:
    info = shown.info
    unit = Unit(info.unit)
    reference = shown.reference
    return PurchaseListItemOut(
        id=row.id,
        position=row.position,
        item=ItemRefOut(id=info.id, name=info.name, sku=info.sku, unit=unit, base_unit=BaseUnit(info.base_unit)),
        category=info.category,
        balance=to_display(info.balance, unit),
        packages=[
            PackageRefOut(id=package.id, name=package.name, factor=package.factor.quantize(FACTOR_PLACES))
            for package in packages
            if package.is_active
        ],
        supplier=_supplier_out(shown),
        supplier_source=shown.source,
        reference_price=pricing.display_price(reference[0], unit) if reference is not None else None,
        reference_source=reference[1] if reference is not None else None,
        last_purchase=(
            PurchaseListLastPurchaseOut(
                quantity_display=to_display(shown.last.quantity_base, unit).quantize(QUANTITY_PLACES),
                unit_price=pricing.display_price(shown.last.unit_cost, unit),
                date=shown.last.received_at,
            )
            if shown.last is not None
            else None
        ),
        problem=shown.problem,
        projected_balance=stock.projected_balance,
        daily_consumption=stock.daily_consumption,
        coverage_days=stock.coverage_days,
    )


def _schedule(purchase_list: PurchaseList, now: datetime) -> tuple[list[date], bool]:
    """`next_dates` and `due_today`, computed on read (D5); the day turns at midnight of the list's zone."""
    if purchase_list.status == PurchaseListStatus.INACTIVE.value:
        return [], False
    today = local_today(purchase_list.timezone, now)
    dates = next_dates(
        frequency=purchase_list.frequency,
        starts_on=purchase_list.starts_on,
        weekdays=purchase_list.weekdays,
        month_day=purchase_list.month_day,
        on_or_after=today,
        count=2,
    )
    return dates, bool(dates) and dates[0] == today


def _last_order_out(row: repository.LastOrderRow | None) -> PurchaseListLastOrderOut | None:
    if row is None:
        return None
    return PurchaseListLastOrderOut(
        id=row.purchase_id,
        code=format_code(row.code_number),
        status=PurchaseDisplayStatus(row.status),
        receiving=row.receiving,
        date=row.placed_at,
    )


async def get_purchase_list_out(
    session: AsyncSession, ctx: TenantContext, list_id: uuid.UUID, *, now: datetime | None = None
) -> PurchaseListDetailOut:
    now = now or datetime.now(UTC)  # read once per request
    purchase_list = await repository.get_purchase_list(session, company_id=ctx.company_id, list_id=list_id)
    if purchase_list is None:
        raise errors.purchase_list_not_found()
    rows = await repository.get_purchase_list_items(session, company_id=ctx.company_id, list_ids=[purchase_list.id])
    item_ids = [row.item_id for row in rows]
    shown = await _resolve(session, ctx, item_ids)
    packages = await get_item_packages(session, ctx, item_ids) if item_ids else {}
    last_orders = await repository.last_orders(session, company_id=ctx.company_id, list_ids=[purchase_list.id])
    stocks = await read_line_stocks(session, ctx, [each.info for each in shown.values()], now=now)
    items = [
        _item_out(row, shown[row.item_id], packages.get(row.item_id, []), stocks[row.item_id]) for row in rows if row.item_id in shown
    ]
    dates, due_today = _schedule(purchase_list, now)
    return PurchaseListDetailOut(
        id=purchase_list.id,
        name=purchase_list.name,
        description=purchase_list.description,
        frequency=purchase_list.frequency,
        weekdays=purchase_list.weekdays,
        month_day=purchase_list.month_day,
        starts_on=purchase_list.starts_on,
        timezone=purchase_list.timezone,
        status=purchase_list.status,
        next_dates=dates,
        due_today=due_today,
        items_count=len(items),
        items_with_problem=sum(1 for item in items if item.problem is not None),
        last_purchase=_last_order_out(last_orders.get(purchase_list.id)),
        created_at=purchase_list.created_at,
        created_by_name=purchase_list.created_by_name,
        updated_at=purchase_list.updated_at,
        updated_by_name=purchase_list.updated_by_name,
        items=items,
    )


async def list_purchase_lists(
    session: AsyncSession, ctx: TenantContext, query: ListPurchaseListsQuery, *, now: datetime | None = None
) -> tuple[list[PurchaseListRowOut], int]:
    now = now or datetime.now(UTC)
    lists, total = await repository.list_purchase_lists(
        session,
        company_id=ctx.company_id,
        status=query.status.value if query.status else None,
        search_name=normalize_name(query.search) if query.search else None,
        offset=query.offset,
        limit=query.page_size,
    )
    list_ids = [each.id for each in lists]
    rows = await repository.get_purchase_list_items(session, company_id=ctx.company_id, list_ids=list_ids)
    shown = await _resolve(session, ctx, list({row.item_id for row in rows}))
    last_orders = await repository.last_orders(session, company_id=ctx.company_id, list_ids=list_ids)
    items_of: dict[uuid.UUID, list[PurchaseListItem]] = defaultdict(list)
    for row in rows:
        items_of[row.list_id].append(row)

    out = []
    for purchase_list in lists:
        own = items_of.get(purchase_list.id, [])
        # The suppliers "Fazer compra" would use today: the shown supplier of the items without problem
        suppliers: dict[uuid.UUID, str] = {}
        for row in own:
            each = shown.get(row.item_id)
            if each is not None and each.problem is None and each.supplier_id is not None and each.supplier_name:
                suppliers[each.supplier_id] = each.supplier_name
        names = sorted(suppliers.values(), key=normalize_name)
        distinct = {normalize_name(name): name for name in names}
        dates, due_today = _schedule(purchase_list, now)
        out.append(
            PurchaseListRowOut(
                id=purchase_list.id,
                name=purchase_list.name,
                frequency=purchase_list.frequency,
                weekdays=purchase_list.weekdays,
                month_day=purchase_list.month_day,
                status=purchase_list.status,
                next_dates=dates,
                due_today=due_today,
                items_count=len(own),
                last_purchase=_last_order_out(last_orders.get(purchase_list.id)),
                supplier_names=sorted(distinct.values(), key=normalize_name)[:SUPPLIER_NAMES_MAX],
                suppliers_count=len(distinct),
                updated_at=purchase_list.updated_at,
            )
        )
    return out, total
