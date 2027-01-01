"""Public contract of the production module.

The operational module uses it (operational decision 51; Production 17, 20 and 22): the reads of the
shared device, by TenantContext, and its writes with the device_id. The stock_count module reads
the estimates of the orders (Production 20 §6.5; count decisions 113, 116 and 133), and the dashboard
will read the semi-prepared items used in other ones (Production 27). Rules for this file: expose functions and types, never ORM models; functions exposed here commit only as the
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
)
from src.modules.production.services.closing import cancel_order, complete_order
from src.modules.production.services.estimates import (
    CountOrders,
    EstimateWindow,
    OrderRefInfo,
    get_cancelled_loss_orders,
    get_count_orders,
    get_item_estimates,
)
from src.modules.production.services.nested_use import NestedSemiUse, get_nested_semi_use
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
    "CountOrders",
    "EstimateWindow",
    "OrderRefInfo",
    "get_cancelled_loss_orders",
    "get_count_orders",
    "get_item_estimates",
    # Semi-prepared items used in other ones, for the dashboard (Production 27)
    "NestedSemiUse",
    "get_nested_semi_use",
]
