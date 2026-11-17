"""Public contract of the production module.

Only the operational module uses it (operational decision 51; Production 17): the reads of
the shared device, by TenantContext, and the opening and closing with the device_id. Rules
for this file: expose functions and types, never ORM models; functions exposed here commit
only as the routes of the app do (each use case owns its transaction).
"""

from src.modules.production.schemas.orders import (
    CancellationRequest,
    ClosedOrderOut,
    CompletionRequest,
    CreatedOrderOut,
    OrderListOut,
    OrderOut,
    OrderPreviewOut,
    OrderSelectionRequest,
    OrdersQuery,
    OrdersSummaryOut,
    OrdersSummaryQuery,
)
from src.modules.production.services.closing import cancel_order, complete_order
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
    "CancellationRequest",
    "ClosedOrderOut",
    "CompletionRequest",
    "CreatedOrderOut",
    "OrderListOut",
    "OrderOut",
    "OrderPreviewOut",
    "OrderSelectionRequest",
    "OrdersQuery",
    "OrdersSummaryOut",
    "OrdersSummaryQuery",
]
