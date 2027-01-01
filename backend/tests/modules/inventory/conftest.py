"""Fixtures of the inventory module tests: companies A and B, the three roles and factories.

Companies and members come from the team test helpers (imported, not changed).
"""

import uuid
from decimal import Decimal

import pytest
from sqlalchemy import delete, func, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from src.modules.auth.database.model import Company
from src.modules.inventory.database.model import (
    ConservationMode,
    InventoryAuditLog,
    LotPortionKind,
    StockLot,
    StockLotAllocation,
    StockLotPortion,
    InventoryCategory,
    InventoryGroup,
    InventoryGroupCategory,
    InventoryItem,
    InventoryItemPackage,
    InventoryItemReplacement,
    StockMovement,
    StockDeclaredLoss,
)
from src.modules.inventory.normalization import normalize_name
from tests.modules.team.conftest import bearer, create_company, create_member


@pytest.fixture
async def company_a(db_session) -> Company:
    return await create_company(db_session, "Trattoria A")


@pytest.fixture
async def company_b(db_session) -> Company:
    return await create_company(db_session, "Bistro B")


@pytest.fixture
async def admin_a(db_session, company_a):
    return await create_member(db_session, company_a, name="Admin A", role="admin")


@pytest.fixture
async def stockist_a(db_session, company_a):
    return await create_member(db_session, company_a, name="Estoquista A", role="stockist")


@pytest.fixture
async def cook_a(db_session, company_a):
    return await create_member(db_session, company_a, name="Cozinheiro A", role="cook")


@pytest.fixture
async def admin_b(db_session, company_b):
    return await create_member(db_session, company_b, name="Admin B", role="admin")


@pytest.fixture
def as_admin(admin_a, company_a) -> dict[str, str]:
    return bearer(admin_a[0], company_a, "admin")


@pytest.fixture
def as_stockist(stockist_a, company_a) -> dict[str, str]:
    return bearer(stockist_a[0], company_a, "stockist")


@pytest.fixture
def as_cook(cook_a, company_a) -> dict[str, str]:
    return bearer(cook_a[0], company_a, "cook")


@pytest.fixture
def count_ctx(admin_a, company_a):
    """The SecurityContext of Admin A, for calling the contract directly (Inventory 28)."""
    from src.modules.auth.public import CompanyRole, SecurityContext

    return SecurityContext(user_id=admin_a[0].id, company_id=company_a.id, role=CompanyRole.ADMIN, name="Admin A")


@pytest.fixture
def headers_of(as_admin, as_stockist, as_cook) -> dict[str, dict[str, str]]:
    """Headers of company A by role name, for tests parametrized by role."""
    return {"admin": as_admin, "stockist": as_stockist, "cook": as_cook}


@pytest.fixture
def as_admin_b(admin_b, company_b) -> dict[str, str]:
    return bearer(admin_b[0], company_b, "admin")


async def insert_category(
    session: AsyncSession, company: Company, created_by, *, name: str, is_active: bool = True
) -> InventoryCategory:
    category = InventoryCategory(
        company_id=company.id,
        created_by=created_by,
        name=name,
        normalized_name=normalize_name(name),
        is_active=is_active,
    )
    session.add(category)
    await session.flush()
    return category


@pytest.fixture
def make_category(db_session, admin_a, admin_b, company_a):
    """Insert a category straight into the database (company A by default)."""

    async def factory(company: Company | None = None, *, name: str, is_active: bool = True):
        company = company or company_a
        creator = admin_a[0].id if company.id == company_a.id else admin_b[0].id
        return await insert_category(db_session, company, creator, name=name, is_active=is_active)

    return factory


async def insert_group(
    session: AsyncSession, company: Company, created_by, *, name: str, is_system: bool = False
) -> InventoryGroup:
    """A common group takes the smallest free color position; the system one has none (Inventory 66)."""
    used = set(await session.scalars(select(InventoryGroup.color_position).where(InventoryGroup.company_id == company.id)))
    group = InventoryGroup(
        company_id=company.id,
        created_by=created_by,
        name=name,
        normalized_name=normalize_name(name),
        is_system=is_system,
        color_position=None if is_system else next(n for n in range(1, len(used) + 2) if n not in used),
    )
    session.add(group)
    await session.flush()
    return group


async def insert_link(session: AsyncSession, group: InventoryGroup, category: InventoryCategory) -> InventoryGroupCategory:
    link = InventoryGroupCategory(
        company_id=group.company_id, created_by=group.created_by, group_id=group.id, category_id=category.id
    )
    session.add(link)
    await session.flush()
    return link


@pytest.fixture
def make_item_group(db_session, admin_a, admin_b, company_a):
    """Insert an item group straight into the database (company A by default, Inventory 46)."""

    async def factory(company: Company | None = None, *, name: str, is_system: bool = False) -> InventoryGroup:
        company = company or company_a
        creator = admin_a[0].id if company.id == company_a.id else admin_b[0].id
        return await insert_group(db_session, company, creator, name=name, is_system=is_system)

    return factory


@pytest.fixture
def link_group_category(db_session):
    """Link a category to a group straight in the database (Inventory 46)."""

    async def factory(group: InventoryGroup, category: InventoryCategory) -> InventoryGroupCategory:
        return await insert_link(db_session, group, category)

    return factory


@pytest.fixture
def audit_rows(db_session):
    """Audit log of a company, oldest first."""

    async def read(company: Company) -> list[InventoryAuditLog]:
        result = await db_session.scalars(
            select(InventoryAuditLog)
            .where(InventoryAuditLog.company_id == company.id)
            .order_by(InventoryAuditLog.created_at, InventoryAuditLog.id)
        )
        return list(result)

    return read


@pytest.fixture
async def category_a(make_category) -> InventoryCategory:
    """Active category of company A used by the item tests."""
    return await make_category(name="Secos")


@pytest.fixture
async def group_a(make_item_group, link_group_category, category_a) -> InventoryGroup:
    """Group of company A with category_a linked (Inventory 47): the default group of the items."""
    group = await make_item_group(name="Mercearia")
    await link_group_category(group, category_a)
    return group


@pytest.fixture
async def group_b(db_session, company_b, admin_b) -> InventoryGroup:
    """Group of company B, the default group of its items."""
    return await insert_group(db_session, company_b, admin_b[0].id, name="Mercearia")


async def default_group(session: AsyncSession, company: Company, created_by) -> InventoryGroup:
    """The "Geral" group of a company, created once: items need a group since Inventory 47."""
    group = await session.scalar(
        select(InventoryGroup).where(InventoryGroup.company_id == company.id, InventoryGroup.normalized_name == "geral")
    )
    return group or await insert_group(session, company, created_by, name="Geral")


def _creator_of(company: Company, company_a: Company, admin_a, admin_b):
    return admin_a[0].id if company.id == company_a.id else admin_b[0].id


@pytest.fixture
def make_item(db_session, company_a, admin_a, admin_b, category_a, group_a, group_b):
    """Insert an item straight into the database (company A, base g shown in kg by default).
    min_stock and max_stock are in the base unit."""

    async def factory(
        company: Company | None = None,
        category: InventoryCategory | None = None,
        group: InventoryGroup | None = None,
        **overrides,
    ):
        company = company or company_a
        if group is None:
            group = group_a if company.id == company_a.id else group_b
        overrides.setdefault("group_id", group.id)
        name = overrides.pop("name", "Milho em conserva")
        sku = overrides.pop("sku", None)
        values = {
            "company_id": company.id,
            "created_by": _creator_of(company, company_a, admin_a, admin_b),
            "category_id": (category or category_a).id,
            "name": name,
            "normalized_name": normalize_name(name),
            "sku": sku,
            "normalized_sku": sku.casefold() if sku else None,
            "base_unit": "g",
            "unit": "kg",
            "min_stock": Decimal(5000),
            "max_stock": Decimal(30000),
        }
        item = InventoryItem(**(values | overrides))
        db_session.add(item)
        await db_session.flush()
        return item

    return factory


@pytest.fixture
def make_package(db_session, company_a, admin_a, admin_b):
    async def factory(item: InventoryItem, *, name: str = "Lata", factor: str = "1200", is_active: bool = True):
        package = InventoryItemPackage(
            company_id=item.company_id,
            created_by=item.created_by,
            item_id=item.id,
            name=name,
            normalized_name=normalize_name(name),
            factor=Decimal(factor),
            is_active=is_active,
        )
        db_session.add(package)
        await db_session.flush()
        return package

    return factory


@pytest.fixture
def add_movement(db_session):
    """Insert a ledger line straight into the database (quantities in the base unit).
    balance_after = balance of the item's last line + quantity, unless the test passes it
    (Transactions 01 §6.6); actor_name defaults to "Admin A"."""

    async def factory(item: InventoryItem, **fields) -> StockMovement:
        quantity = Decimal(str(fields.pop("quantity", "1000")))
        if "balance_after" not in fields:
            previous = await db_session.scalar(
                select(StockMovement.balance_after)
                .where(StockMovement.item_id == item.id)
                .order_by(StockMovement.entry_number.desc())
                .limit(1)
            )
            fields["balance_after"] = (previous or Decimal(0)) + quantity
        values = {
            "company_id": item.company_id,
            "created_by": item.created_by,
            "item_id": item.id,
            "movement_type": "initial_balance",
            "input_quantity": quantity,
            "input_unit": "g",
            "applied_factor": Decimal(1),
            "quantity": quantity,
            "actor_name": "Admin A",
        }
        movement = StockMovement(**(values | fields))
        db_session.add(movement)
        await db_session.flush()
        return movement

    return factory


@pytest.fixture
def with_cost(add_movement):
    """Initial balance in the base unit at a cost per base unit."""

    async def factory(item, quantity: int | str, cost: str):
        quantity, cost = Decimal(str(quantity)), Decimal(cost)
        return await add_movement(
            item,
            quantity=str(quantity),
            input_unit=item.base_unit,
            total_value=(quantity * cost).quantize(Decimal("0.01")),
            unit_cost=cost,
            average_cost_after=cost,
        )

    return factory


@pytest.fixture
def item_payload(category_a, group_a):
    """The body of Inventory 02 §4.2 with a group of company A and its linked category."""

    def build(**overrides) -> dict:
        body = {
            "name": "Milho em conserva",
            "sku": "PRD-00124",
            "group_id": str(group_a.id),
            "category_id": str(category_a.id),
            "description": "Peso drenado. Marca preferida: Exemplo.",
            "unit": "kg",
            "min_stock": "5",
            "max_stock": "30",
            "packages": [
                {"name": "Lata", "factor": {"quantity": "1.2", "unit": "kg"}},
                {"name": "Caixa", "factor": {"quantity": "14.4", "unit": "kg"}},
            ],
            "initial_stock": {"quantity": "10", "package_index": 0},
            "initial_cost": {"total_value": "129.00"},
        }
        return body | overrides

    return build


def error(response) -> dict:
    return response.json()["error"]


# Inventory 03 §10: one item per stock level (minimum 5,000 g, maximum 30,000 g), cost R$ 0.01/g
LEVEL_SCENARIO = [
    ("Açúcar", 0, True),
    ("Batata", 1500, True),
    ("Cebola", 2500, True),
    ("Damasco", 4000, True),
    ("Ervilha", 10000, True),
    ("Farinha", 40000, True),
    ("Gengibre", 1000, False),
]
SCENARIO_COST = Decimal("0.01")


@pytest.fixture
def add_balance(add_movement):
    """Initial balance in grams at R$ 0.01/g (no line for a zero balance)."""

    async def factory(item: InventoryItem, grams: int, cost: Decimal = SCENARIO_COST):
        if grams == 0:
            return None
        return await add_movement(
            item,
            quantity=str(grams),
            total_value=(Decimal(grams) * cost).quantize(Decimal("0.01")),
            unit_cost=cost,
            average_cost_after=cost,
        )

    return factory


@pytest.fixture
async def level_scenario(make_item, add_balance) -> dict[str, InventoryItem]:
    items = {}
    for name, grams, is_active in LEVEL_SCENARIO:
        item = await make_item(name=name, is_active=is_active)
        await add_balance(item, grams)
        items[name] = item
    return items


ITEMS_URL = "/api/v1/inventory/items"

# Inventory 04 §4.5: from grams to units, two boxes of 12 for R$ 96.00
@pytest.fixture
async def created_item(client, as_admin, item_payload) -> dict:
    """Milho em conserva registered through the route: Lata 1.2 kg, Caixa 14.4 kg and
    10 cans for R$ 129.00 (Inventory 02 §4.2). Returns the ItemOut."""
    response = await client.post(ITEMS_URL, json=item_payload(), headers=as_admin)
    assert response.status_code == 201, response.text
    return response.json()["data"]


@pytest.fixture
async def reversed_balance(created_item, db_session, add_movement) -> StockMovement:
    """The reversal of the initial balance of created_item, as the old change of base unit wrote it (its
    route left in Inventory 63, its lines stay in the ledgers)."""
    item = await db_session.get(InventoryItem, uuid.UUID(created_item["id"]))
    balance = await db_session.scalar(select(StockMovement).where(StockMovement.item_id == item.id))
    return await add_movement(
        item, movement_type="reversal", reversal_of_id=balance.id, quantity="-12000", input_quantity=Decimal(-10),
        input_unit=None, package_id=balance.package_id, applied_factor=balance.applied_factor, total_value=Decimal(-129),
    )  # fmt: skip


def package_id(item: dict, name: str) -> str:
    return next(package["id"] for package in item["packages"] if package["name"] == name)


async def purge_company(session: AsyncSession, company_id) -> None:
    """Remove the inventory data of a company committed by a test (Inventory 04 §10).

    The audit log refuses DELETE, so its user triggers are switched off inside this
    transaction only (the table owner may do it). Test code only, never the app.
    """
    await session.execute(text("ALTER TABLE inventory_audit_logs DISABLE TRIGGER USER"))
    await session.execute(delete(InventoryAuditLog).where(InventoryAuditLog.company_id == company_id))
    await session.execute(text("ALTER TABLE inventory_audit_logs ENABLE TRIGGER USER"))
    await session.execute(delete(StockDeclaredLoss).where(StockDeclaredLoss.company_id == company_id))
    # The links of the changes of unit hold their items (RESTRICT, Inventory 62)
    await session.execute(delete(InventoryItemReplacement).where(InventoryItemReplacement.company_id == company_id))
    # Items cascade to packages and ledger lines (the ledger guard lets the cascade through)
    await session.execute(delete(InventoryItem).where(InventoryItem.company_id == company_id))
    # After the items (RESTRICT); the links go with the groups (CASCADE, Inventory 46)
    await session.execute(delete(InventoryGroup).where(InventoryGroup.company_id == company_id))
    await session.execute(delete(InventoryCategory).where(InventoryCategory.company_id == company_id))
    # After the recipes and orders that hold them (RESTRICT, Tech-spec 10 and Production 07)
    await session.execute(delete(ConservationMode).where(ConservationMode.company_id == company_id))
    # Vendors before suppliers (composite RESTRICT foreign key, Inventory 52)
    from src.modules.inventory.database.supplier_model import Supplier, SupplierVendor

    await session.execute(delete(SupplierVendor).where(SupplierVendor.company_id == company_id))
    await session.execute(delete(Supplier).where(Supplier.company_id == company_id))


@pytest.fixture
async def committed_company(db_engine):
    """A company whose requests run in real sessions with real commits: concurrency tests,
    and history order (now() ties inside the single transaction of db_session).

    Yields the session factory, the company, headers by role an active category and a group with it linked;
    purge_company and the deletion of users and company clean everything afterwards.
    """
    from sqlalchemy.ext.asyncio import async_sessionmaker

    from src.core.database.session import get_db
    from src.main import app
    from src.modules.auth.database.model import User

    factory = async_sessionmaker(db_engine, expire_on_commit=False)

    async def get_real_db():
        async with factory() as session:
            yield session

    async with factory() as session:
        company = await create_company(session, "Commits Reais")
        admin, _ = await create_member(session, company, name="Admin C", role="admin")
        cook, _ = await create_member(session, company, name="Cozinheiro C", role="cook")
        category = await insert_category(session, company, admin.id, name="Secos")
        group = await insert_group(session, company, admin.id, name="Mercearia")
        await insert_link(session, group, category)
        await session.commit()
    app.dependency_overrides[get_db] = get_real_db
    try:
        yield {
            "factory": factory,
            "company": company,
            "category": category,
            "group": group,
            "admin": bearer(admin, company, "admin"),
            "admin_id": admin.id,
            "cook": bearer(cook, company, "cook"),
        }
    finally:
        app.dependency_overrides.pop(get_db, None)
        async with factory() as session:
            await purge_company(session, company.id)
            await session.execute(delete(User).where(User.id.in_([admin.id, cook.id])))
            await session.execute(delete(Company).where(Company.id == company.id))
            await session.commit()


ADMIN_PASSWORD = "Senha@2026"


@pytest.fixture
async def admin_password(db_session, company_a) -> dict:
    """An admin of company A with a real Argon2 hash (Transactions 04): the reversal asks for
    the password. Returns the user and the headers."""
    from src.modules.auth.security.password import hash_password

    user, _ = await create_member(
        db_session, company_a, name="Gerente A", role="admin", password_hash=await hash_password(ADMIN_PASSWORD)
    )
    return {"user": user, "headers": bearer(user, company_a, "admin")}


@pytest.fixture
def make_conservation_mode(db_session, company_a, admin_a, admin_b):
    """Insert a conservation mode straight into the database (company A by default; hours)."""

    async def factory(
        company: Company | None = None,
        *,
        name: str = "Refrigerado",
        temperature_range: str = "até 4 °C",
        default_hours: int = 72,
        max_hours: int | None = 120,
        is_active: bool = True,
    ) -> ConservationMode:
        company = company or company_a
        mode = ConservationMode(
            company_id=company.id,
            created_by=_creator_of(company, company_a, admin_a, admin_b),
            name=name,
            normalized_name=normalize_name(name),
            temperature_range=temperature_range,
            default_shelf_life_hours=default_hours,
            max_shelf_life_hours=max_hours,
            is_active=is_active,
        )
        db_session.add(mode)
        await db_session.flush()
        return mode

    return factory


@pytest.fixture
def usage_checks(monkeypatch):
    """Replace the registered usage checks of the conservation modes (Inventory 16 §6.6) with
    the given fakes for one test; without arguments, no consumer is registered."""
    from src.modules.inventory.services import conservation_modes

    def install(*checks):
        monkeypatch.setattr(conservation_modes, "_usage_checks", list(checks))

    install()
    return install


@pytest.fixture
def make_lot(db_session, add_movement, make_conservation_mode):
    """A lot of a semi-prepared item straight into the database (Inventory 17 §10): an
    Entrada de produção of `quantity` (base unit, at `cost` per base unit) carrying the lot,
    its allocation, and the portions. Dates are relative to now: `expires_in` and
    `produced_ago` in hours. `portions=(count, quantity)` portions the lot; None = whole."""
    from datetime import UTC, datetime, timedelta

    modes: dict = {}

    async def factory(
        item: InventoryItem,
        *,
        code: str,
        quantity: str | int = "1000",
        expires_in: float = 72,
        produced_ago: float = 1,
        portions: tuple[int, str] | None = None,
        cost: str = "0.01",
        origin_unlotted: bool = False,
    ) -> StockLot:
        now = datetime.now(UTC)
        quantity = Decimal(str(quantity))
        produced_at = now - timedelta(hours=produced_ago)
        expires_at = now + timedelta(hours=expires_in)
        if expires_at <= produced_at:
            produced_at = expires_at - timedelta(hours=1)
        mode = await _mode_of(item)
        reference_id = uuid.uuid4()
        if portions:
            count, each = portions[0], Decimal(portions[1])
            remainder = quantity - count * each
        else:
            count, each, remainder = None, None, None
        lot = StockLot(
            company_id=item.company_id,
            created_by=item.created_by,
            item_id=item.id,
            code=code,
            origin="production",
            reference_id=reference_id,
            conservation_mode_id=mode.id,
            conservation_mode_name=mode.name,
            temperature_range=mode.temperature_range,
            shelf_life_hours=72,
            produced_at=produced_at,
            expires_at=expires_at,
            origin_unlotted=origin_unlotted,
            initial_quantity=quantity,
            balance=quantity,
            portioning="portions" if portions else "whole",
            portion_quantity=each,
            portion_count=count,
            remainder_quantity=remainder or None,
            created_by_name="Admin A",
        )
        db_session.add(lot)
        await db_session.flush()
        unit_cost = Decimal(cost)
        previous = await db_session.scalar(
            select(StockMovement.average_cost_after)
            .where(StockMovement.item_id == item.id)
            .order_by(StockMovement.entry_number.desc())
            .limit(1)
        )
        balance = await db_session.scalar(
            select(StockMovement.balance_after)
            .where(StockMovement.item_id == item.id)
            .order_by(StockMovement.entry_number.desc())
            .limit(1)
        ) or Decimal(0)
        average = unit_cost if previous is None or balance == 0 else (
            (balance * previous + quantity * unit_cost) / (balance + quantity)
        ).quantize(Decimal("0.00000001"))
        movement = await add_movement(
            item,
            movement_type="production_output",
            quantity=str(quantity),
            input_unit=item.base_unit,
            total_value=(quantity * unit_cost).quantize(Decimal("0.01")),
            unit_cost=unit_cost,
            average_cost_after=average,
            origin="production",
            reference_id=reference_id,
            reference_code=code,
            lot_id=lot.id,
        )
        db_session.add(
            StockLotAllocation(company_id=item.company_id, movement_id=movement.id, lot_id=lot.id, quantity=quantity)
        )
        if portions:
            rows = [
                StockLotPortion(company_id=item.company_id, lot_id=lot.id, number=n, kind=LotPortionKind.PORTION, quantity=each)
                for n in range(1, count + 1)
            ]
            if remainder:
                rows.append(
                    StockLotPortion(
                        company_id=item.company_id, lot_id=lot.id, number=count + 1, kind=LotPortionKind.REMAINDER, quantity=remainder
                    )
                )
        else:
            rows = [StockLotPortion(company_id=item.company_id, lot_id=lot.id, number=1, kind=LotPortionKind.WHOLE, quantity=quantity)]
        db_session.add_all(rows)
        await db_session.flush()
        return lot

    async def _mode_of(item: InventoryItem) -> ConservationMode:
        if item.company_id not in modes:
            company = await db_session.get(Company, item.company_id)
            modes[item.company_id] = await make_conservation_mode(company, name="Refrigerado Lotes")
        return modes[item.company_id]

    return factory


@pytest.fixture
def add_unlotted(add_movement):
    """Balance of a semi-prepared item outside any lot, as before the lots (decision 48): a
    plain initial balance line at `cost` per base unit, without allocation."""

    async def factory(item: InventoryItem, quantity: str | int, cost: str = "0.01") -> StockMovement:
        quantity, unit_cost = Decimal(str(quantity)), Decimal(cost)
        return await add_movement(
            item,
            quantity=str(quantity),
            input_unit=item.base_unit,
            total_value=(quantity * unit_cost).quantize(Decimal("0.01")),
            unit_cost=unit_cost,
            average_cost_after=unit_cost,
        )

    return factory


async def assert_lot_invariants(session: AsyncSession, item: InventoryItem) -> None:
    """Inventory 17 §6.5 (decision 50): the balance of each lot is the sum of its allocations;
    the allocations of a line add up to its quantity; the lots never hold more than the item
    (decision 44)."""
    lots = list(await session.scalars(select(StockLot).where(StockLot.item_id == item.id)))
    for lot in lots:
        await session.refresh(lot)
        total = await session.scalar(
            select(func.coalesce(func.sum(StockLotAllocation.quantity), 0)).where(StockLotAllocation.lot_id == lot.id)
        )
        assert lot.balance == total, f"lot {lot.code}: balance {lot.balance} != allocations {total}"
    allocated = (
        await session.execute(
            select(StockMovement.id, StockMovement.quantity, func.sum(StockLotAllocation.quantity))
            .join(StockLotAllocation, StockLotAllocation.movement_id == StockMovement.id)
            .where(StockMovement.item_id == item.id)
            .group_by(StockMovement.id, StockMovement.quantity)
        )
    ).all()
    for movement_id, quantity, total in allocated:
        assert quantity == total, f"line {movement_id}: quantity {quantity} != allocations {total}"
    balance = await session.scalar(
        select(StockMovement.balance_after)
        .where(StockMovement.item_id == item.id)
        .order_by(StockMovement.entry_number.desc())
        .limit(1)
    ) or Decimal(0)
    assert sum((lot.balance for lot in lots), Decimal(0)) <= balance


async def seed_committed_lot(
    company_data,
    *,
    code: str = "OP-2026-001",
    quantity: int = 2000,
    expires_in: float = 48,
    portions: tuple[int, int] | None = None,
) -> tuple[InventoryItem, StockLot]:
    """A semi-prepared item (ml shown in L) with one lot, committed in the company of
    committed_company (concurrency tests)."""
    from datetime import UTC, datetime, timedelta

    company, admin_id = company_data["company"], company_data["admin_id"]
    async with company_data["factory"]() as session:
        item = InventoryItem(
            company_id=company.id, created_by=admin_id, category_id=company_data["category"].id, group_id=company_data["group"].id, name=f"Molho {code}",
            normalized_name=normalize_name(f"Molho {code}"), base_unit="ml", unit="l", min_stock=Decimal(0),
            max_stock=Decimal(100000), kind="semi_prepared",
        )
        mode = ConservationMode(
            company_id=company.id, created_by=admin_id, name=f"Modo {code}", normalized_name=normalize_name(f"Modo {code}"),
            temperature_range="até 4 °C", default_shelf_life_hours=72,
        )
        session.add_all([item, mode])
        await session.flush()
        now = datetime.now(UTC)
        reference_id = uuid.uuid4()
        lot = StockLot(
            company_id=company.id, created_by=admin_id, item_id=item.id, code=code, origin="production",
            reference_id=reference_id, conservation_mode_id=mode.id, conservation_mode_name=mode.name,
            temperature_range=mode.temperature_range, shelf_life_hours=72,
            produced_at=now - timedelta(hours=100), expires_at=now + timedelta(hours=expires_in),
            origin_unlotted=False, initial_quantity=Decimal(quantity), balance=Decimal(quantity),
            portioning="portions" if portions else "whole",
            portion_quantity=Decimal(portions[1]) if portions else None, portion_count=portions[0] if portions else None,
            created_by_name="Admin C",
        )
        session.add(lot)
        await session.flush()
        entry = StockMovement(
            company_id=company.id, created_by=admin_id, item_id=item.id, movement_type="production_output",
            input_quantity=Decimal(quantity), input_unit="ml", applied_factor=Decimal(1), quantity=Decimal(quantity),
            total_value=(Decimal(quantity) * Decimal("0.01")).quantize(Decimal("0.01")), unit_cost=Decimal("0.01"),
            average_cost_after=Decimal("0.01"), actor_name="Admin C", balance_after=Decimal(quantity),
            origin="production", reference_id=reference_id, reference_code=code, lot_id=lot.id,
        )
        session.add(entry)
        await session.flush()
        session.add(StockLotAllocation(company_id=company.id, movement_id=entry.id, lot_id=lot.id, quantity=Decimal(quantity)))
        if portions:
            rows = [
                StockLotPortion(company_id=company.id, lot_id=lot.id, number=n, kind=LotPortionKind.PORTION, quantity=Decimal(portions[1]))
                for n in range(1, portions[0] + 1)
            ]
        else:
            rows = [StockLotPortion(company_id=company.id, lot_id=lot.id, number=1, kind=LotPortionKind.WHOLE, quantity=Decimal(quantity))]
        session.add_all(rows)
        await session.flush()
        await session.commit()
    return item, lot


# --- suppliers (Inventory 52) -----------------------------------------------------------------


async def insert_supplier(
    session: AsyncSession, company: Company, created_by, *, name: str, is_active: bool = True, description: str | None = None
):
    from src.modules.inventory.database.supplier_model import Supplier

    supplier = Supplier(
        company_id=company.id,
        created_by=created_by,
        name=name,
        normalized_name=normalize_name(name),
        description=description,
        is_active=is_active,
    )
    session.add(supplier)
    await session.flush()
    return supplier


async def insert_vendor(
    session: AsyncSession, supplier, created_by, *, name: str, phone: str = "11987654321", is_primary: bool = False
):
    from src.modules.inventory.database.supplier_model import SupplierVendor

    vendor = SupplierVendor(
        company_id=supplier.company_id,
        supplier_id=supplier.id,
        created_by=created_by,
        name=name,
        normalized_name=normalize_name(name),
        phone=phone,
        is_primary=is_primary,
    )
    session.add(vendor)
    await session.flush()
    return vendor


@pytest.fixture
def make_supplier(db_session, admin_a, admin_b, company_a):
    """Insert a supplier straight into the database (company A by default)."""

    async def factory(company: Company | None = None, *, name: str, is_active: bool = True, description: str | None = None):
        company = company or company_a
        creator = admin_a[0].id if company.id == company_a.id else admin_b[0].id
        return await insert_supplier(
            db_session, company, creator, name=name, is_active=is_active, description=description
        )

    return factory


@pytest.fixture
def make_vendor(db_session, admin_a, admin_b, company_a):
    """Insert a vendor straight into the database, in the supplier's company."""

    async def factory(supplier, *, name: str, phone: str = "11987654321", is_primary: bool = False):
        creator = admin_a[0].id if supplier.company_id == company_a.id else admin_b[0].id
        return await insert_vendor(db_session, supplier, creator, name=name, phone=phone, is_primary=is_primary)

    return factory


@pytest.fixture
def link_supplier(db_session, admin_a, admin_b, company_a):
    """Link an item to a supplier straight in the database (Inventory 53). price is per BASE unit."""

    async def factory(supplier, item, price: Decimal | None = None):
        from datetime import UTC, datetime

        from src.modules.inventory.database.supplier_model import SupplierItem

        creator = admin_a[0].id if supplier.company_id == company_a.id else admin_b[0].id
        link = SupplierItem(
            company_id=supplier.company_id,
            supplier_id=supplier.id,
            item_id=uuid.UUID(str(getattr(item, "id", item))),
            created_by=creator,
            price=price,
            price_source="manual" if price is not None else None,
            price_updated_at=datetime.now(UTC) if price is not None else None,
        )
        db_session.add(link)
        await db_session.flush()
        return link

    return factory


@pytest.fixture
def replace_item(db_session, count_ctx):
    """Changes the unit of an item (Inventory 62), without the other modules: `old` base units of it are
    worth `new` base units of the one that takes its place. Returns the new InventoryItem."""
    from src.modules.inventory.conversion import UnitConversion
    from src.modules.inventory.schemas.items import BaseUnit, Unit
    from src.modules.inventory.services.replacement import stage_replacement
    from src.modules.inventory.units import base_unit_of

    async def factory(item: InventoryItem, unit: str, old: str, new: str) -> InventoryItem:
        conversion = UnitConversion(BaseUnit(item.base_unit), base_unit_of(Unit(unit)), Decimal(old), Decimal(new))
        _, created = await stage_replacement(
            db_session, count_ctx, item, conversion, Unit(unit), from_balance=True, review_token=uuid.uuid4().hex
        )
        return await db_session.get(InventoryItem, created.id)

    return factory
