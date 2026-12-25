import logging

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware

from src.core.config import get_settings
from src.core.errors import register_error_handlers
from src.core.health import router as health_router
from src.core.logging import setup_logging
from src.core.schemas import ErrorResponse
from src.modules.auth.router import router as auth_router
from src.modules.inventory.routers.categories import router as inventory_categories_router
from src.modules.inventory.routers.groups import router as inventory_groups_router
from src.modules.inventory.routers.conservation_modes import router as inventory_conservation_modes_router
from src.modules.inventory.routers.items import router as inventory_items_router
from src.modules.inventory.routers.label_uses import router as inventory_label_uses_router
from src.modules.inventory.routers.lots import router as inventory_lots_router
from src.modules.inventory.routers.movements import router as inventory_movements_router
from src.modules.inventory.routers.packages import router as inventory_packages_router
from src.modules.inventory.routers.suppliers import router as inventory_suppliers_router
from src.modules.operational.routers.declared import router as operational_declared_router
from src.modules.operational.routers.devices import router as operational_devices_router
from src.modules.operational.routers.protected import router as operational_protected_router
from src.modules.operational.routers.reading import router as operational_reading_router
from src.modules.production.routers.orders import router as production_orders_router
from src.modules.purchasing import public as purchasing_public
from src.modules.purchasing.routers.purchase_lists import router as purchasing_purchase_lists_router
from src.modules.purchasing.routers.purchases import router as purchasing_purchases_router
from src.modules.purchasing.routers.receipts import router as purchasing_receipts_router
from src.modules.production.services.item_replacement import production_replacement
from src.modules.production.services.shelf_lives import conservation_mode_usage as production_mode_usage
from src.modules.inventory import public as inventory_public
from src.modules.recipes import public as recipes_public
from src.modules.recipes.routers.categories import router as recipes_categories_router
from src.modules.recipes.routers.recipes import router as recipes_recipes_router
from src.modules.sales import public as sales_public
from src.modules.sales.router import router as sales_router
from src.modules.sales.router import status_router as sales_status_router
from src.modules.stock_count import public as stock_count_public
from src.modules.stock_count.routers.executions import router as stock_count_executions_router
from src.modules.stock_count.routers.groups import router as stock_count_groups_router
from src.modules.stock_count.routers.items import router as stock_count_items_router
from src.modules.stock_count.routers.routines import router as stock_count_routines_router
from src.modules.team.router import router as team_router

setup_logging()

logger = logging.getLogger(__name__)


NO_STORE_PREFIXES = (
    "/api/v1/auth",
    "/api/v1/team",
    "/api/v1/inventory",
    "/api/v1/recipes",
    "/api/v1/production",
    "/api/v1/operational",
    "/api/v1/sales",
    "/api/v1/stock-count",
    "/api/v1/purchasing",
)


def create_app() -> FastAPI:
    settings = get_settings()

    app = FastAPI(
        title="RistoApp API",
        version="1.0.0",
        docs_url=None if settings.is_production else "/docs",
        redoc_url=None if settings.is_production else "/redoc",
        openapi_url=None if settings.is_production else "/openapi.json",
        responses={
            422: {"model": ErrorResponse, "description": "Validation Error"},
            500: {"model": ErrorResponse, "description": "Internal Server Error"},
        },
    )

    # With credentials allowed, origins must be explicit (never "*")
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins_list,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type"],
    )

    register_error_handlers(app)

    # Modules that use a conservation mode report how, without the inventory importing them
    # (Inventory 16 §6.6, Tech-spec 10 §6.5)
    inventory_public.register_usage_check(recipes_public.conservation_mode_usage)
    # Composition only: the production module stays out of every public.py (decision 1)
    inventory_public.register_usage_check(production_mode_usage)
    # The modules that follow the change of the unit of an item, in the order they do it (Inventory 62 §6.3)
    inventory_public.register_replacement_handler(recipes_public.recipe_replacement)
    inventory_public.register_replacement_handler(purchasing_public.purchasing_replacement)
    inventory_public.register_replacement_handler(production_replacement)
    inventory_public.register_replacement_handler(stock_count_public.stock_count_replacement)
    inventory_public.register_replacement_handler(sales_public.sales_replacement)

    # Auth responses carry tokens, team responses carry personal data and temporary
    # passwords, inventory responses carry the restaurant costs and employee names in the
    # history, recipes responses carry costs and prices, and production responses carry the
    # real cost of the orders, and operational responses carry pairing codes and the device cookie:
    # never cache them, errors included (Spec 08 §6, Team 01 §6.4, Inventory 01 §6.9, Tech-spec 01,
    # Production 01, Operational 01)
    @app.middleware("http")
    async def no_store_sensitive_responses(request: Request, call_next):
        response = await call_next(request)
        if request.url.path.startswith(NO_STORE_PREFIXES):
            response.headers["Cache-Control"] = "no-store"
        return response

    app.include_router(health_router)
    app.include_router(auth_router)
    app.include_router(team_router)
    app.include_router(inventory_categories_router)
    app.include_router(inventory_groups_router)
    app.include_router(inventory_items_router)
    app.include_router(inventory_packages_router)
    app.include_router(inventory_suppliers_router)
    app.include_router(inventory_movements_router)
    app.include_router(inventory_conservation_modes_router)
    app.include_router(inventory_lots_router)
    app.include_router(inventory_label_uses_router)
    app.include_router(recipes_categories_router)
    app.include_router(recipes_recipes_router)
    app.include_router(production_orders_router)
    app.include_router(operational_devices_router)
    app.include_router(operational_reading_router)
    app.include_router(operational_declared_router)
    app.include_router(operational_protected_router)
    app.include_router(sales_router)
    app.include_router(sales_status_router)
    app.include_router(stock_count_groups_router)
    app.include_router(stock_count_routines_router)
    app.include_router(stock_count_executions_router)
    app.include_router(stock_count_items_router)
    app.include_router(purchasing_purchases_router)
    app.include_router(purchasing_purchase_lists_router)
    app.include_router(purchasing_receipts_router)

    return app


app = create_app()


def main():
    logger.info("Starting the RistoApp backend application...")


if __name__ == "__main__":
    main()
