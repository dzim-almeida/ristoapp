import dataclasses
import uuid
from collections.abc import AsyncIterator
from datetime import UTC, datetime, timedelta

import jwt
import pytest
from fastapi import APIRouter, Depends
from httpx import ASGITransport, AsyncClient
from sqlalchemy import Column, MetaData, String, Table, delete, event, select
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

from src.core.config import get_settings
from src.core.database.base import (
    NAMING_CONVENTION,
    AuditMixin,
    TenantMixin,
    TimestampMixin,
    UUIDPrimaryKeyMixin,
)
from src.core.database.session import get_db
from src.core.errors import NotFoundError
from src.main import create_app
from src.modules.auth.database.model import Company, CompanyRole, User
from src.modules.auth.dependencies import (
    AdminContext,
    CurrentContext,
    SecurityContext,
    require_roles,
)
from src.modules.auth.security.tokens import create_access_token, generate_refresh_token

pytestmark = pytest.mark.anyio

USER_ID = uuid.uuid4()
COMPANY_ID = uuid.uuid4()


# --- test-only business model ------------------------------------------------------
# Its own metadata, so Base.metadata (and the schema sync test of Spec 02) never
# sees it. Stub tables let the foreign keys resolve without being created.


class TenantTestBase(DeclarativeBase):
    metadata = MetaData(naming_convention=NAMING_CONVENTION)


Table("companies", TenantTestBase.metadata, Column("id", UUID(as_uuid=True), primary_key=True))
Table("users", TenantTestBase.metadata, Column("id", UUID(as_uuid=True), primary_key=True))


class TenantItem(UUIDPrimaryKeyMixin, TimestampMixin, TenantMixin, AuditMixin, TenantTestBase):
    __tablename__ = "test_tenant_items"

    name: Mapped[str] = mapped_column(String(50), nullable=False)


# --- test routes (never registered on the production app) ---------------------------------

router = APIRouter(prefix="/test-protected")


@router.get("/me")
async def me(ctx: CurrentContext) -> dict:
    return {
        "user_id": str(ctx.user_id),
        "company_id": str(ctx.company_id),
        "role": ctx.role.value,
        "name": ctx.name,
    }


@router.get("/admin")
async def admin_only(ctx: AdminContext) -> dict:
    return {"role": ctx.role.value}


@router.get("/stock")
async def admin_or_stockist(
    ctx: SecurityContext = Depends(require_roles(CompanyRole.ADMIN, CompanyRole.STOCKIST)),
) -> dict:
    return {"role": ctx.role.value}


@router.get("/items/{item_id}")
async def get_item(
    item_id: uuid.UUID, ctx: CurrentContext, session: AsyncSession = Depends(get_db)
) -> dict:
    # Rule 2: read by id always filtered by the company of the context
    item = await session.scalar(
        select(TenantItem).where(TenantItem.id == item_id, TenantItem.company_id == ctx.company_id)
    )
    if item is None:
        raise NotFoundError()
    return {"id": str(item.id), "name": item.name}


@pytest.fixture
async def protected_client(db_session) -> AsyncIterator[AsyncClient]:
    app = create_app()
    app.include_router(router)

    async def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        yield client


def bearer(role: CompanyRole = CompanyRole.ADMIN, company_id: uuid.UUID = COMPANY_ID) -> dict:
    token = create_access_token(
        user_id=USER_ID, company_id=company_id, role=role, name="Carlos Almeida"
    )
    return {"Authorization": f"Bearer {token}"}


def error(response) -> dict:
    return response.json()["error"]


# --- security context ---------------------------------------------------------------


async def test_valid_token_builds_the_security_context(protected_client):
    """Spec 08 · case 01."""
    response = await protected_client.get("/test-protected/me", headers=bearer(CompanyRole.COOK))

    assert response.status_code == 200
    assert response.json() == {
        "user_id": str(USER_ID),
        "company_id": str(COMPANY_ID),
        "role": "cook",
        "name": "Carlos Almeida",
    }


def _expired_token() -> str:
    now = datetime.now(UTC)
    payload = {
        "sub": str(USER_ID), "cid": str(COMPANY_ID), "role": "admin", "name": "Carlos Almeida",
        "type": "access", "iat": now - timedelta(hours=1), "exp": now - timedelta(minutes=5),
    }
    return jwt.encode(payload, get_settings().SECRET_KEY, algorithm="HS256")


def _tampered_token() -> str:
    header, payload, signature = bearer()["Authorization"].removeprefix("Bearer ").split(".")
    return f"{header}.{payload}.{signature[:-4]}AAAA"


@pytest.mark.parametrize(
    "headers",
    [
        pytest.param({}, id="case-02-no-header"),
        pytest.param({"Authorization": "Basic abc"}, id="case-03-basic-scheme"),
        pytest.param({"Authorization": f"Bearer {_expired_token()}"}, id="case-04-expired"),
        pytest.param({"Authorization": f"Bearer {_tampered_token()}"}, id="case-05-tampered"),
        pytest.param(
            {"Authorization": f"Bearer {generate_refresh_token()[0]}"}, id="case-06-refresh-token"
        ),
    ],
)
async def test_invalid_credentials_get_access_token_invalid(protected_client, headers):
    """Spec 08 · cases 02 to 06."""
    response = await protected_client.get("/test-protected/me", headers=headers)

    assert response.status_code == 401
    assert error(response)["code"] == "ACCESS_TOKEN_INVALID"
    assert response.headers["www-authenticate"] == "Bearer"


@pytest.mark.parametrize(
    ("path", "role", "status"),
    [
        pytest.param("/test-protected/admin", CompanyRole.COOK, 403, id="case-07"),
        pytest.param("/test-protected/admin", CompanyRole.ADMIN, 200, id="case-08"),
        pytest.param("/test-protected/stock", CompanyRole.STOCKIST, 200, id="case-09"),
        pytest.param("/test-protected/stock", CompanyRole.COOK, 403, id="case-10"),
        pytest.param("/test-protected/stock", CompanyRole.ADMIN, 200, id="stock-admin"),
        pytest.param("/test-protected/admin", CompanyRole.STOCKIST, 403, id="admin-stockist"),
    ],
)
async def test_require_roles(protected_client, path, role, status):
    """Spec 08 · cases 07 to 10."""
    response = await protected_client.get(path, headers=bearer(role))

    assert response.status_code == status
    if status == 403:
        assert error(response)["code"] == "FORBIDDEN_ROLE"


async def test_security_context_runs_no_database_query(protected_client, db_engine):
    """Spec 08 · case 11."""
    statements: list[str] = []

    def count(conn, cursor, statement, *args):
        statements.append(statement)

    event.listen(db_engine.sync_engine, "before_cursor_execute", count)
    try:
        response = await protected_client.get("/test-protected/me", headers=bearer())
    finally:
        event.remove(db_engine.sync_engine, "before_cursor_execute", count)

    assert response.status_code == 200
    assert statements == []


def test_security_context_is_immutable():
    """Spec 08 · case 12."""
    ctx = SecurityContext(
        user_id=USER_ID, company_id=COMPANY_ID, role=CompanyRole.ADMIN, name="Carlos Almeida"
    )

    with pytest.raises(dataclasses.FrozenInstanceError):
        ctx.company_id = uuid.uuid4()  # type: ignore[misc]


async def test_openapi_documents_bearer_authentication(protected_client):
    schema = (await protected_client.get("/openapi.json")).json()

    assert schema["components"]["securitySchemes"]["HTTPBearer"]["scheme"] == "bearer"
    assert schema["paths"]["/test-protected/me"]["get"]["security"] == [{"HTTPBearer": []}]


# --- tenant isolation ------------------------------------------------------------------------


def test_tenant_and_audit_mixins_define_restricted_columns():
    """Spec 08 · case 13."""
    table = TenantItem.__table__
    company_id, created_by = table.c.company_id, table.c.created_by

    assert company_id.nullable is False and created_by.nullable is False
    [company_fk] = company_id.foreign_keys
    [user_fk] = created_by.foreign_keys
    assert (company_fk.target_fullname, company_fk.ondelete) == ("companies.id", "RESTRICT")
    assert (user_fk.target_fullname, user_fk.ondelete) == ("users.id", "RESTRICT")
    assert "ix_test_tenant_items_company_id" in {index.name for index in table.indexes}


@pytest.fixture
async def tenant_table(db_session):
    """Create the test table inside the test transaction (DDL is rolled back too)."""
    connection = await db_session.connection()
    await connection.run_sync(lambda sync_conn: TenantItem.__table__.create(sync_conn))


async def _company_with_item(session, name: str) -> tuple[Company, TenantItem]:
    user = User(name="Carlos Almeida", email=f"{uuid.uuid4().hex[:8]}@ristoapp.com", password_hash="x")
    company = Company(corporate_name=f"{name} Ltda.", trade_name=name)
    session.add_all([user, company])
    await session.flush()
    item = TenantItem(name="Farinha", company_id=company.id, created_by=user.id)
    session.add(item)
    await session.flush()
    return company, item


async def test_deleting_a_company_with_business_rows_fails(db_session, tenant_table):
    """Spec 08 · case 14."""
    company, _ = await _company_with_item(db_session, "RistoApp Matriz")

    with pytest.raises(IntegrityError) as exc:
        await db_session.execute(delete(Company).where(Company.id == company.id))

    assert exc.value.orig.diag.constraint_name == "fk_test_tenant_items_company_id_companies"


async def test_reading_another_company_record_returns_404(protected_client, db_session, tenant_table):
    """Spec 08 · case 15."""
    mine, my_item = await _company_with_item(db_session, "Meu Restaurante")
    _, other_item = await _company_with_item(db_session, "Outro Restaurante")

    own = await protected_client.get(f"/test-protected/items/{my_item.id}", headers=bearer(company_id=mine.id))
    foreign = await protected_client.get(
        f"/test-protected/items/{other_item.id}", headers=bearer(company_id=mine.id)
    )

    assert own.status_code == 200
    assert foreign.status_code == 404
    assert error(foreign)["code"] == "NOT_FOUND"


# --- no-store on auth routes ---------------------------------------------------------------------


async def test_login_error_is_not_cached(client):
    """Spec 08 · case 16."""
    response = await client.post(
        "/api/v1/auth/login", json={"email": "ninguem@ristoapp.com", "password": "senha-errada"}
    )

    assert response.status_code == 401
    assert response.headers["cache-control"] == "no-store"


async def test_register_success_is_not_cached(client):
    """Spec 08 · case 17."""
    response = await client.post(
        "/api/v1/auth/register",
        json={
            "name": "Carlos Almeida",
            "email": "carlos@ristoapp.com.br",
            "phone": "11987654321",
            "password": "uma-senha-longa",
            "corporate_name": "RistoApp Matriz Ltda.",
            "trade_name": "RistoApp Matriz",
            "cnpj": "11222333000181",
            "accept_terms": True,
        },
    )

    assert response.status_code == 201
    assert response.headers["cache-control"] == "no-store"
