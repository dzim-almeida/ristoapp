from collections.abc import AsyncIterator
from typing import Annotated

import pytest
from fastapi import FastAPI, HTTPException, Query
from httpx import ASGITransport, AsyncClient
from pydantic import BaseModel, Field, field_validator

from src.core.errors import AppError, ConflictError, NotFoundError, register_error_handlers
from src.core.schemas import PaginatedResponse, PaginationParams, SuccessResponse


class Company(BaseModel):
    cnpj: str

    @field_validator("cnpj")
    @classmethod
    def validate_cnpj(cls, value: str) -> str:
        if value != "valid":
            raise ValueError("CNPJ inválido.")
        return value


class RegisterPayload(BaseModel):
    email: str
    company: Company


class LoginPayload(BaseModel):
    password: str = Field(min_length=8)


class Item(BaseModel):
    name: str


ITEMS = [Item(name=f"item-{i}") for i in range(5)]


def build_app() -> FastAPI:
    app = FastAPI()
    register_error_handlers(app)

    @app.get("/success", response_model=SuccessResponse[Item])
    async def success() -> SuccessResponse[Item]:
        return SuccessResponse(data=Item(name="Flour"))

    @app.get("/items", response_model=PaginatedResponse[Item])
    async def list_items(
        params: Annotated[PaginationParams, Query()],
    ) -> PaginatedResponse[Item]:
        page = ITEMS[params.offset : params.offset + params.page_size]
        return PaginatedResponse.build(page, len(ITEMS), params)

    @app.post("/register")
    async def register(payload: RegisterPayload) -> None:
        return None

    @app.post("/login")
    async def login(payload: LoginPayload) -> None:
        return None

    @app.get("/app-error")
    async def app_error() -> None:
        raise AppError(409, "EMAIL_ALREADY_REGISTERED", "Este e-mail já está cadastrado.", field="email")

    @app.get("/app-error-headers")
    async def app_error_headers() -> None:
        raise AppError(
            401,
            "ACCESS_TOKEN_INVALID",
            "Sessão expirada.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    @app.get("/not-found")
    async def not_found() -> None:
        raise NotFoundError()

    @app.get("/conflict-custom")
    async def conflict_custom() -> None:
        raise ConflictError(code="CNPJ_ALREADY_REGISTERED", message="CNPJ já cadastrado.", field="cnpj")

    @app.get("/http-exception")
    async def http_exception() -> None:
        raise HTTPException(status_code=418, detail="raw detail")

    @app.get("/crash")
    async def crash() -> None:
        raise RuntimeError("secret internal detail")

    return app


@pytest.fixture
async def client() -> AsyncIterator[AsyncClient]:
    transport = ASGITransport(app=build_app(), raise_app_exceptions=False)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        yield client


def error_body(code: str, message: str, field: str | None = None, details: list | None = None) -> dict:
    return {
        "success": False,
        "error": {"code": code, "message": message, "field": field, "details": details or []},
    }


@pytest.mark.anyio
async def test_success_route_returns_envelope(client: AsyncClient) -> None:
    """Spec CORE-01 · case 06."""
    response = await client.get("/success")

    assert response.status_code == 200
    assert response.json() == {"success": True, "data": {"name": "Flour"}}


@pytest.mark.anyio
async def test_app_error_returns_error_envelope(client: AsyncClient) -> None:
    """Spec CORE-01 · case 07."""
    response = await client.get("/app-error")

    assert response.status_code == 409
    assert response.json() == error_body(
        "EMAIL_ALREADY_REGISTERED", "Este e-mail já está cadastrado.", field="email"
    )


@pytest.mark.anyio
async def test_app_error_keeps_headers(client: AsyncClient) -> None:
    """Spec CORE-01 · case 08."""
    response = await client.get("/app-error-headers")

    assert response.status_code == 401
    assert response.headers["WWW-Authenticate"] == "Bearer"
    assert response.json()["error"]["code"] == "ACCESS_TOKEN_INVALID"


@pytest.mark.anyio
async def test_not_found_error_uses_defaults(client: AsyncClient) -> None:
    """Spec CORE-01 · case 09."""
    response = await client.get("/not-found")

    assert response.status_code == 404
    assert response.json() == error_body("NOT_FOUND", "Recurso não encontrado.")


@pytest.mark.anyio
async def test_app_error_subclass_accepts_overrides(client: AsyncClient) -> None:
    """Spec CORE-01 · case 10."""
    response = await client.get("/conflict-custom")

    assert response.status_code == 409
    assert response.json() == error_body("CNPJ_ALREADY_REGISTERED", "CNPJ já cadastrado.", field="cnpj")


@pytest.mark.anyio
async def test_validation_error_is_normalized(client: AsyncClient) -> None:
    """Spec CORE-01 · cases 11 and 12."""
    response = await client.post("/register", json={"company": {"cnpj": "wrong"}})

    assert response.status_code == 422
    body = response.json()
    assert body["success"] is False
    assert body["error"]["code"] == "VALIDATION_ERROR"
    assert body["error"]["message"] == "Verifique os campos destacados."
    assert body["error"]["field"] is None
    details = {item["field"]: item["message"] for item in body["error"]["details"]}
    assert details["company.cnpj"] == "CNPJ inválido."
    assert "email" in details


@pytest.mark.anyio
async def test_validation_error_with_invalid_json_body_has_null_field(client: AsyncClient) -> None:
    response = await client.post(
        "/register", content="not json", headers={"Content-Type": "application/json"}
    )

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"
    assert all(item["field"] is None for item in response.json()["error"]["details"])


@pytest.mark.anyio
async def test_validation_error_does_not_echo_input(client: AsyncClient) -> None:
    """Spec CORE-01 · case 20."""
    response = await client.post("/login", json={"password": "short-1"})

    assert response.status_code == 422
    assert "short-1" not in response.text
    assert response.json()["error"]["details"][0]["field"] == "password"


@pytest.mark.anyio
@pytest.mark.parametrize(
    ("query", "field"),
    [("page=0", "page"), ("page_size=101", "page_size")],
)
async def test_pagination_out_of_bounds_returns_422(client: AsyncClient, query: str, field: str) -> None:
    """Spec CORE-01 · cases 13 and 14."""
    response = await client.get(f"/items?{query}")

    assert response.status_code == 422
    body = response.json()
    assert body["error"]["code"] == "VALIDATION_ERROR"
    assert [item["field"] for item in body["error"]["details"]] == [field]


@pytest.mark.anyio
async def test_pagination_beyond_last_page_returns_empty_data(client: AsyncClient) -> None:
    """Spec CORE-01 · case 15."""
    response = await client.get("/items?page=3&page_size=2")
    beyond = await client.get("/items?page=9&page_size=2")

    assert response.json() == {
        "success": True,
        "data": [{"name": "item-4"}],
        "meta": {"page": 3, "page_size": 2, "total_items": 5, "total_pages": 3},
    }
    assert beyond.status_code == 200
    assert beyond.json()["data"] == []
    assert beyond.json()["meta"]["total_pages"] == 3


@pytest.mark.anyio
async def test_unknown_route_returns_not_found_envelope(client: AsyncClient) -> None:
    """Spec CORE-01 · case 16."""
    response = await client.get("/does-not-exist")

    assert response.status_code == 404
    assert response.json() == error_body("NOT_FOUND", "Recurso não encontrado.")


@pytest.mark.anyio
async def test_wrong_method_returns_method_not_allowed_envelope(client: AsyncClient) -> None:
    """Spec CORE-01 · case 17."""
    response = await client.delete("/success")

    assert response.status_code == 405
    assert response.headers["Allow"] == "GET"
    assert response.json() == error_body("METHOD_NOT_ALLOWED", "Método não permitido.")


@pytest.mark.anyio
async def test_unhandled_exception_returns_internal_error_without_details(client: AsyncClient) -> None:
    """Spec CORE-01 · case 18."""
    response = await client.get("/crash")

    assert response.status_code == 500
    assert response.json() == error_body(
        "INTERNAL_ERROR", "Ocorreu um erro inesperado. Tente novamente."
    )
    assert "secret" not in response.text


@pytest.mark.anyio
async def test_generic_http_exception_returns_http_error_envelope(client: AsyncClient) -> None:
    """Spec CORE-01 · case 19."""
    response = await client.get("/http-exception")

    assert response.status_code == 418
    assert response.json() == error_body("HTTP_ERROR", "Não foi possível processar a requisição.")
