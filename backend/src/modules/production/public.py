"""Public contract of the production module.

The operational module uses it (operational decision 51; Production 17 and 20): the reads of the
shared device, by TenantContext, and its writes with the device_id. The stock_count module reads
the estimates of the orders (Production 20 §6.5; count decisions 113, 116 and 133); the dashboard
reads the yield of a period (Production 22). Rules for this
file: expose functions and types, never ORM models; functions exposed here commit only as the
routes of the app do (each use case owns its transaction).
"""

from src.modules.production.schemas.orders import (
    AnyClosedOrderOut,
    AnyOrderOut,
    CancellationRequest,
    ClosedOrderCookOut,
    ClosedOrderOut,
    CompletionRequest,
    CreatedOrderOut,
    OrderCookOut,
    OrderListOut,
    OrderOut,
    OrderPreviewOut,
    OrderSelectionRequest,
    OrdersQuery,
    OrdersSummaryOut,
    OrdersSummaryQuery,
    YieldFilter,
)
from src.modules.production.services.closing import cancel_order, complete_order
from src.modules.production.services.estimates import (
    CompletedOrderCosts,
    CountOrders,
    EstimateWindow,
    OrderRefInfo,
    get_cancelled_loss_orders,
    get_completed_order_costs,
    get_count_orders,
    get_item_estimates,
)
from src.modules.production.services.label_reading import read_label
from src.modules.production.services.yield_summary import YieldSummary, get_yield_summary
from src.modules.production.services.opening import open_orders, preview_orders
from src.modules.production.services.reading import get_order_out, list_orders
from src.modules.production.services.reading import get_summary as get_orders_summary

__all__ = [
    # Reads of the device, by TenantContext (Production 17)
    "get_order_out",
    "get_orders_summary",
    "list_orders",
    "preview_orders",
    # Writes of the device, with the device_id
    "cancel_order",
    "complete_order",
    "open_orders",
    "read_label",
    # Bodies and answers of those routes
    "AnyClosedOrderOut",
    "AnyOrderOut",
    "CancellationRequest",
    "ClosedOrderCookOut",
    "ClosedOrderOut",
    "CompletionRequest",
    "CreatedOrderOut",
    "OrderCookOut",
    "OrderListOut",
    "OrderOut",
    "OrderPreviewOut",
    "OrderSelectionRequest",
    "OrdersQuery",
    "OrdersSummaryOut",
    "OrdersSummaryQuery",
    # What the stock count reads (Production 20)
    "CompletedOrderCosts",
    "CountOrders",
    "EstimateWindow",
    "OrderRefInfo",
    "get_cancelled_loss_orders",
    "get_completed_order_costs",
    "get_count_orders",
    "get_item_estimates",
    # The yield of a period, for the dashboard (Production 22)
    "YieldFilter",
    "YieldSummary",
    "get_yield_summary",
]
