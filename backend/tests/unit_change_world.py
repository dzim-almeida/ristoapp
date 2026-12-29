"""A company worked through its routes, with an item in use in every module: the ground of the change of
unit (Inventory 63). Real sessions and commits; everything is removed at the end."""

import itertools
import uuid
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from decimal import Decimal

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import delete, select, text
from sqlalchemy.ext.asyncio import async_sessionmaker

from src.core.database.base import Base
from src.core.database.session import get_db
from src.main import app
from src.modules.auth.database.model import Company, User
from src.modules.auth.security.password import hash_password
from src.modules.inventory.conversion import UnitConversion
from src.modules.inventory.database.model import InventoryItem, InventoryItemReplacement, StockMovement
from src.modules.inventory.valuation import stock_value
from src.modules.stock_count.database.model import StockCountGroup, StockCountGroupItem
from tests.item_replacement import confirm, preview
from tests.modules.inventory.conftest import ADMIN_PASSWORD, insert_category, insert_group, insert_link, purge_company
from tests.modules.production.conftest import purge_production
from tests.modules.purchasing.conftest import purge_purchasing
from tests.modules.recipes.conftest import purge_recipes
from tests.modules.sales.conftest import purge_sales
from tests.modules.stock_count.conftest import purge_stock_count
from tests.modules.team.conftest import bearer, create_company, create_member
from tests.test_item_references_guard import REPLACED

INVENTORY = "/api/v1/inventory"
RECIPES = "/api/v1/recipes"
PURCHASES = "/api/v1/purchasing/purchases"
LISTS = "/api/v1/purchasing/purchase-lists"
ORDERS = "/api/v1/production/orders"
COUNTS = "/api/v1/stock-count"
SALES = "/api/v1/sales"
REASON = "Lançado em duplicidade"


class Kitchen:
    """The calls of an admin. `send` returns the answer; the others fail the test when it is refused."""

    def __init__(self, client: AsyncClient, headers: dict, factory, *, company_id, category_id, group_id) -> None:
        self.client, self.headers, self.factory = client, headers, factory
        self.company_id, self.category_id, self.group_id = company_id, category_id, group_id
        self._numbers = itertools.count(1)
        self.recipe_category = self.mode = None

    def name(self, prefix: str) -> str:
        return f"{prefix} {next(self._numbers)}"

    async def send(self, method: str, path: str, body: dict | None = None):
        return await self.client.request(method, path, json=body, headers=self.headers)

    async def done(self, method: str, path: str, body: dict | None = None):
        response = await self.send(method, path, body)
        assert response.status_code in (200, 201, 204), f"{method} {path}: {response.status_code} {response.text}"
        return response.json()["data"] if response.content else None

    # --- bodies (the stress sends them on its own) ---

    def item_body(self, name: str, stock: str, value: str | None, unit: str = "kg", **extra) -> dict:
        body = {
            "name": name, "group_id": str(self.group_id), "category_id": str(self.category_id), "unit": unit,
            "min_stock": "2", "max_stock": "20", "packages": [], "initial_stock": {"quantity": stock, "unit": unit},
        }  # fmt: skip
        return body | ({"initial_cost": {"total_value": value}} if value else {}) | extra

    def recipe_body(self, *lines, **extra) -> dict:
        return {
            "recipe_type": "final_dish", "name": self.name("Prato"), "category_id": self.recipe_category, "portions": 1,
            "items": [self.recipe_line(*line) for line in lines], "steps": ["Montar e servir."], "labor_cost": "0.00",
            "additional_costs": "0.00", "other_fees": "0.00", "markup": "2.80", "menu_price": "42.00",
        } | extra  # fmt: skip

    def recipe_line(self, item_id, quantity: str = "0.200", unit: str = "kg") -> dict:
        return {"inventory_item_id": str(item_id), "unit": unit, "gross_quantity": quantity, "correction_factor": "1.00"}

    def purchase_body(self, item_id, quantity: str = "5", unit: str = "kg", supplier_id=None) -> dict:
        line = {"item_id": str(item_id), "quantity": quantity, "unit": unit}
        if supplier_id is not None:
            line["supplier_id"] = supplier_id
        return {"name": self.name("Compra"), "items": [line]}

    def list_body(self, *item_ids) -> dict:
        return {"name": self.name("Lista"), "frequency": "daily", "item_ids": [str(each) for each in item_ids]}

    def movement_body(self, item_id, movement_type: str = "production_use", quantity: str = "0.5", unit: str = "kg") -> dict:
        body = {"movement_type": movement_type, "item_id": str(item_id), "quantity": quantity, "unit": unit}
        return body | ({"cost": {"unit_price": "50.00"}} if movement_type == "purchase" else {"reason": "Uso na cozinha"})

    # --- registrations ---

    async def base(self) -> None:
        """What the recipes and the orders need."""
        self.recipe_category = (await self.done("POST", f"{RECIPES}/categories", {"name": "Pratos", "group": "dish"}))["id"]
        self.base_category = (await self.done("POST", f"{RECIPES}/categories", {"name": "Bases", "group": "production"}))["id"]
        self.mode = (
            await self.done("POST", f"{INVENTORY}/conservation-modes", {
                "name": "Refrigerado", "temperature_range": "até 4 °C", "default_shelf_life": {"value": 3, "unit": "days"},
            })
        )["id"]  # fmt: skip

    async def item(self, name: str = "Queijo", stock: str = "10", value: str | None = "500.00", **extra) -> str:
        return (await self.done("POST", f"{INVENTORY}/items", self.item_body(name, stock, value, **extra)))["id"]

    async def supplier(self, item_id, name: str = "Laticínios Sul", price: str | None = "50.00") -> str:
        supplier_id = (await self.done("POST", f"{INVENTORY}/suppliers", {"name": name}))["id"]
        await self.done("POST", f"{INVENTORY}/suppliers/{supplier_id}/items", {"item_id": str(item_id), "price": price})
        return supplier_id

    async def recipe(self, *lines, **extra) -> dict:
        return await self.done("POST", f"{RECIPES}/recipes", self.recipe_body(*lines, **extra))

    async def base_recipe(self, *lines, **extra) -> dict:
        """A sub-recipe of 2 kg, which an order produces."""
        body = {
            "recipe_type": "sub_recipe", "name": self.name("Base"), "category_id": self.base_category, "control_unit": "kg",
            "yield_quantity": "2.000", "portions": 10, "items": [self.recipe_line(*line) for line in lines],
            "steps": ["Misturar bem."], "labor_cost": "0.00", "losses_cost": "0.00", "min_stock": "1.000",
            "max_stock": "10.000", "initial_stock": "0.000",
            "shelf_lives": [{"conservation_mode_id": self.mode, "value": 3, "unit": "days"}],
        }  # fmt: skip
        return await self.done("POST", f"{RECIPES}/recipes", body | extra)

    async def order(self, recipe: dict, quantity: str = "2") -> dict:
        [order] = await self.done("POST", ORDERS, {"lines": [{"recipe_id": recipe["id"], "quantity": quantity}]})
        return order

    async def count(self, *item_ids, start: bool = True) -> dict:
        body = {"name": self.name("Contagem"), "scope": "items", "item_ids": [str(each) for each in item_ids], "start": start}
        return await self.done("POST", f"{COUNTS}/executions", body)

    async def finalize(self, execution_id) -> None:
        """Every card sent, then the finalization of the admin (Stock-Count 50 and 51)."""
        path = f"{COUNTS}/executions/{execution_id}"
        for card in (await self.done("GET", path))["groups"]:
            await self.done("POST", f"{path}/cards/{card['id']}/submit")
        await self.done("POST", f"{path}/submit")

    async def count_group(self, *item_ids) -> dict:
        """A count group of before Stock-Count 53: no route writes it any more, but the rows stay."""
        async with self.factory() as session:
            owner = (await session.get(InventoryItem, uuid.UUID(str(item_ids[0])))).created_by
            name = self.name("Grupo")
            group = StockCountGroup(
                company_id=self.company_id, created_by=owner, name=name, normalized_name=name.lower(), last_changed_by_name="Admin R"
            )
            session.add(group)
            await session.flush()
            session.add_all(
                StockCountGroupItem(company_id=self.company_id, group_id=group.id, item_id=uuid.UUID(str(each)), position=n)
                for n, each in enumerate(item_ids)
            )
            await session.commit()
            return {"id": str(group.id)}

    async def in_use_everywhere(self) -> dict:
        """Queijo, 10 kg at R$ 50.00/kg, in every module, next to Tomate."""
        await self.base()
        cheese = await self.item(packages=[{"name": "Peça 5 kg", "factor": {"quantity": "5", "unit": "kg"}}])
        tomato = await self.item("Tomate", "50", "400.00")
        supplier = await self.supplier(cheese)
        pizza = await self.recipe((cheese, "0.200"), (tomato, "0.300"), name="Pizza")
        base = await self.base_recipe((cheese, "1.000"), (tomato, "1.000"), name="Molho de queijo")
        purchase = await self.done("POST", PURCHASES, self.purchase_body(cheese, supplier_id=supplier))
        return {
            "cheese": cheese, "tomato": tomato, "supplier": supplier, "pizza": pizza, "base": base, "purchase": purchase,
            "list": await self.done("POST", LISTS, self.list_body(cheese, tomato)),
            "group": await self.count_group(tomato, cheese),
            "count": await self.count(cheese, tomato, start=False),
            "order": await self.order(base),
        }  # fmt: skip

    # --- the change ---

    async def preview(self, item_id, **body):
        return await preview(self.client, self.headers, item_id, **body)

    async def confirm(self, item_id, token, **body):
        return await confirm(self.client, self.headers, item_id, token, **body)

    async def checked(self, item_id, **body) -> dict:
        response = await self.preview(item_id, **body)
        assert response.status_code == 200, response.text
        return response.json()["data"]

    # --- what the database holds ---

    async def still_pointing_to(self, item_id) -> dict[str, int]:
        """Live rows of each module (REPLACED) that point to the item; the links of suppliers stay as history."""
        found = {}
        async with self.factory() as session:
            for column in sorted(REPLACED - {"supplier_items.item_id"}):
                table, name = column.split(".")
                query = f"SELECT count(*) FROM {table} WHERE {name} = :item" + _LIVE.get(table, "")
                if count := await session.scalar(text(query), {"item": str(item_id)}):
                    found[column] = count
        return found

    async def lines(self, *item_ids) -> list[StockMovement]:
        stmt = select(StockMovement).where(StockMovement.item_id.in_([uuid.UUID(str(each)) for each in item_ids]))
        async with self.factory() as session:
            return list(await session.scalars(stmt.order_by(StockMovement.entry_number)))

    async def assert_the_books_close(self, *item_ids) -> Decimal:
        """Every balance follows from the one before, and the value of the ledger is the value of the stock.
        Returns the value of the items together."""
        total = Decimal(0)
        for item_id in item_ids:
            balance = Decimal(0)
            lines = await self.lines(item_id)
            for line in lines:
                balance += line.quantity
                assert line.balance_after == balance >= 0, (item_id, line.entry_number)
            ledger = sum((line.total_value for line in lines), Decimal(0))
            if lines:
                stock = stock_value(lines[-1].balance_after, lines[-1].average_cost_after)
                assert abs(stock - ledger) <= Decimal("0.01") * len(lines), (item_id, stock, ledger)
            total += ledger
        return total

    async def links(self) -> list[InventoryItemReplacement]:
        stmt = select(InventoryItemReplacement).where(InventoryItemReplacement.company_id == self.company_id)
        async with self.factory() as session:
            return list(await session.scalars(stmt.order_by(InventoryItemReplacement.created_at)))


# What makes a row of these tables live: the closed ones are history and stay with the old item
_LIVE = {
    "purchase_items": " AND status = 'pending' AND purchase_id IN (SELECT id FROM purchases WHERE status IN ('draft', 'placed'))",
    "production_order_items": " AND order_id IN (SELECT id FROM production_orders WHERE status = 'pending')",
    "stock_count_items": " AND execution_id IN (SELECT id FROM stock_count_executions WHERE status IN"
    " ('draft', 'in_progress', 'awaiting_validation'))",
}


def ratio_of(link: InventoryItemReplacement) -> UnitConversion:
    return UnitConversion(link.old_base_unit, link.new_base_unit, link.old_quantity, link.new_quantity)


@asynccontextmanager
async def kitchen_of(factory, name: str) -> AsyncIterator[Kitchen]:
    async with factory() as session:
        company = await create_company(session, name)
        admin, _ = await create_member(
            session, company, name="Admin R", role="admin", password_hash=await hash_password(ADMIN_PASSWORD)
        )
        category = await insert_category(session, company, admin.id, name="Secos")
        group = await insert_group(session, company, admin.id, name="Mercearia")
        await insert_link(session, group, category)
        await session.commit()
    try:
        # An unhandled error becomes the 500 a browser would see
        transport = ASGITransport(app=app, raise_app_exceptions=False)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            yield Kitchen(
                client, bearer(admin, company, "admin"), factory, company_id=company.id, category_id=category.id, group_id=group.id
            )
    finally:
        async with factory() as session:
            for purge in (purge_sales, purge_production, purge_stock_count, purge_purchasing, purge_recipes, purge_company):
                await purge(session, company.id)
            await session.execute(delete(User).where(User.id == admin.id))
            await session.execute(delete(Company).where(Company.id == company.id))
            await session.commit()


@pytest.fixture
def real_factory(db_engine):
    """Every request in a session of its own, with real commits."""
    factory = async_sessionmaker(db_engine, expire_on_commit=False)

    async def get_real_db():
        async with factory() as session:
            yield session

    app.dependency_overrides[get_db] = get_real_db
    yield factory
    app.dependency_overrides.pop(get_db, None)


@pytest.fixture
async def kitchen(real_factory):
    async with kitchen_of(real_factory, "Troca de Unidade") as kitchen:
        yield kitchen


async def database_state(factory) -> dict[str, tuple[int, str | None]]:
    """Rows and a digest of the content of every table."""
    state = {}
    async with factory() as session:
        for table in Base.metadata.tables:
            row = await session.execute(text(f'SELECT count(*), md5(string_agg(t::text, chr(10) ORDER BY t::text)) FROM "{table}" t'))
            state[table] = tuple(row.one())
    return state
