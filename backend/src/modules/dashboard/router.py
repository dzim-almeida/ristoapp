"""The routes of the dashboard: one per section, admin only, each failing alone (dashboard decision 37)."""

from fastapi import APIRouter

from src.modules.dashboard.dependencies import admin_dependency
from src.modules.dashboard.routers.context import router as context_router
from src.modules.dashboard.routers.financial import router as financial_router
from src.modules.dashboard.routers.history import router as history_router
from src.modules.dashboard.routers.production_count import router as production_count_router
from src.modules.dashboard.routers.purchases_pending import router as purchases_pending_router
from src.modules.dashboard.routers.sales_menu import router as sales_menu_router
from src.modules.dashboard.routers.stock import router as stock_router

router = APIRouter(prefix="/api/v1/dashboard", tags=["dashboard"], dependencies=[admin_dependency])
router.include_router(context_router)
router.include_router(financial_router)
router.include_router(history_router)
router.include_router(stock_router)
router.include_router(sales_menu_router)
router.include_router(production_count_router)
router.include_router(purchases_pending_router)
