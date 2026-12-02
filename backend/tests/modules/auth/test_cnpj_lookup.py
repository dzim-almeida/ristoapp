"""Auth 19: company data by CNPJ (BrasilAPI), with a simulated transport. No real external call."""

import asyncio
import json
import logging
from collections.abc import Callable
from datetime import UTC, datetime, timedelta

import httpx
import pytest
from sqlalchemy import func, select

from src.core.config import get_settings
from src.modules.auth.cnpj_lookup import fetch_company_data
from src.modules.auth.database.model import CnpjLookup
from src.modules.auth.router import get_cnpj_http_client
from src.modules.auth.schema import CnpjLookupStatus

pytestmark = pytest.mark.anyio

URL = "/api/v1/auth/cnpj-lookup"
CNPJ = "11.222.333/0001-81"
CNPJ_DIGITS = "11222333000181"
ALPHANUMERIC_CNPJ = "12.ABC.345/01DE-35"

BRASILAPI_BODY = {
    "cnpj": CNPJ_DIGITS,
    "razao_social": "LA PIAZZA RESTAURANTE LTDA",
    "nome_fantasia": "LA PIAZZA",
    "cep": 63500000,
    "descricao_tipo_de_logradouro": "RUA",
    "logradouro": "FLORIANO PEIXOTO",
    "numero": "120",
    "complemento": "",
    "bairro": "CENTRO",
    "municipio": "IGUATU",
    "uf": "CE",
}

Handler = Callable[[httpx.Request], httpx.Response]


def answer(status: int = 200, body: object = None, **overrides) -> Handler:
    payload = {**BRASILAPI_BODY, **overrides} if body is None else body

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(status, json=payload)

    return handler


class Recorder:
    """Simulated BrasilAPI that records the requested URLs."""

    def __init__(self, handler: Handler) -> None:
        self.handler = handler
        self.urls: list[str] = []

    def __call__(self, request: httpx.Request) -> httpx.Response:
        self.urls.append(str(request.url))
        return self.handler(request)


async def fetch(handler: Handler, cnpj: str = CNPJ_DIGITS):
    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        return await fetch_company_data(client, cnpj)


@pytest.fixture
def brasilapi():
    """Points the route at a simulated BrasilAPI; returns the recorder to inspect the calls."""
    from src.main import app

    recorder = Recorder(answer())

    async def override():
        async with httpx.AsyncClient(transport=httpx.MockTransport(recorder)) as client:
            yield client

    app.dependency_overrides[get_cnpj_http_client] = override
    try:
        yield recorder
    finally:
        app.dependency_overrides.pop(get_cnpj_http_client, None)


@pytest.fixture
def auth_logs(caplog):
    # The auth loggers do not propagate to the root handler used by caplog
    auth_logger = logging.getLogger("src.modules.auth")
    auth_logger.addHandler(caplog.handler)
    try:
        yield caplog
    finally:
        auth_logger.removeHandler(caplog.handler)


async def lookup(client, cnpj: str = CNPJ, ip: str = "203.0.113.7", **extra):
    return await client.post(URL, json={"cnpj": cnpj, **extra}, headers={"X-Forwarded-For": ip})


async def stored_lookups(session) -> int:
    return (await session.execute(select(func.count()).select_from(CnpjLookup))).scalar_one()


# --- conversion and results ----------------------------------------------------------


async def test_full_answer_is_converted():
    """Auth 19 · case 1."""
    result = await fetch(answer())

    assert result.status == CnpjLookupStatus.FOUND
    assert result.corporate_name == "LA PIAZZA RESTAURANTE LTDA"
    assert result.trade_name == "LA PIAZZA"
    assert result.address.model_dump() == {
        "zip_code": "63500000",
        "street": "RUA FLORIANO PEIXOTO",
        "number": "120",
        "complement": None,
        "district": "CENTRO",
        "city": "IGUATU",
        "state": "CE",
    }


async def test_empty_trade_name_becomes_null():
    """Auth 19 · case 2."""
    result = await fetch(answer(nome_fantasia="  "))

    assert result.trade_name is None


async def test_empty_number_becomes_sn_and_empty_complement_null():
    """Auth 19 · case 3."""
    result = await fetch(answer(numero="", complemento=" "))

    assert (result.address.number, result.address.complement) == ("S/N", None)


async def test_address_without_city_is_dropped():
    """Auth 19 · case 4."""
    result = await fetch(answer(municipio=""))

    assert result.status == CnpjLookupStatus.FOUND
    assert result.address is None
    assert result.corporate_name == "LA PIAZZA RESTAURANTE LTDA"


@pytest.mark.parametrize("overrides", [{"cep": "6350000"}, {"uf": "XX"}])
async def test_invalid_zip_code_or_state_drops_the_address(overrides):
    """Auth 19 · case 5."""
    result = await fetch(answer(**overrides))

    assert result.status == CnpjLookupStatus.FOUND
    assert result.address is None


async def test_numeric_zip_code_keeps_its_leading_zero():
    """Auth 19 · case 1 (Revisão 1): BrasilAPI may send the CEP as a number."""
    result = await fetch(answer(cep=1310100, uf="SP"))

    assert result.address.zip_code == "01310100"


async def test_street_already_starting_with_its_type_is_not_repeated():
    """Auth 19 · case 6."""
    result = await fetch(answer(logradouro="RUA FLORIANO PEIXOTO"))

    assert result.address.street == "RUA FLORIANO PEIXOTO"


async def test_missing_corporate_name_is_unavailable():
    """Auth 19 · case 7."""
    body = {key: value for key, value in BRASILAPI_BODY.items() if key != "razao_social"}

    result = await fetch(answer(body=body))

    assert result.status == CnpjLookupStatus.UNAVAILABLE
    assert result.corporate_name is None


async def test_too_long_corporate_name_becomes_null():
    """Auth 19 · case 8."""
    result = await fetch(answer(razao_social="X" * 201))

    assert result.status == CnpjLookupStatus.FOUND
    assert result.corporate_name is None
    assert result.trade_name == "LA PIAZZA"


@pytest.mark.parametrize("status", [404, 400])
async def test_unknown_cnpj_is_not_found(status):
    """Auth 19 · case 9."""
    result = await fetch(answer(status=status, body={"message": "CNPJ não encontrado"}))

    assert result.model_dump() == {
        "status": CnpjLookupStatus.NOT_FOUND,
        "corporate_name": None,
        "trade_name": None,
        "address": None,
    }


def invalid_json(request: httpx.Request) -> httpx.Response:
    return httpx.Response(200, content=b"<html>not json</html>")


@pytest.mark.parametrize(
    "handler", [answer(status=500), answer(status=429), invalid_json], ids=["500", "429", "json"]
)
async def test_external_failure_is_unavailable(handler):
    """Auth 19 · case 10."""
    result = await fetch(handler)

    assert result.status == CnpjLookupStatus.UNAVAILABLE


async def test_connection_error_is_unavailable():
    """Auth 19 · case 11."""

    def refuse(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("connection refused", request=request)

    assert (await fetch(refuse)).status == CnpjLookupStatus.UNAVAILABLE


async def test_slow_answer_is_unavailable_within_the_timeout(monkeypatch):
    """Auth 19 · case 12."""
    monkeypatch.setattr(get_settings(), "CNPJ_LOOKUP_TIMEOUT_SECONDS", 0.1)

    async def slow(request: httpx.Request) -> httpx.Response:
        await asyncio.sleep(2)
        return httpx.Response(200, json=BRASILAPI_BODY)

    started = asyncio.get_running_loop().time()
    result = await fetch(slow)

    assert result.status == CnpjLookupStatus.UNAVAILABLE
    assert asyncio.get_running_loop().time() - started < 1


# --- route and validation ------------------------------------------------------------


async def test_route_sends_digits_only_and_returns_found(client, brasilapi):
    """Auth 19 · case 13."""
    response = await lookup(client)

    assert response.status_code == 200
    assert response.json()["data"]["status"] == "found"
    assert brasilapi.urls == [f"{get_settings().CNPJ_LOOKUP_URL}/{CNPJ_DIGITS}"]


async def test_invalid_cnpj_is_422_without_lookup(client, db_session, brasilapi):
    """Auth 19 · case 14."""
    response = await lookup(client, cnpj="11.222.333/0001-82")

    assert response.status_code == 422
    assert {"field": "cnpj", "message": "CNPJ inválido."} in response.json()["error"]["details"]
    assert brasilapi.urls == []
    assert await stored_lookups(db_session) == 0


async def test_alphanumeric_cnpj_is_not_supported_without_lookup(client, db_session, brasilapi):
    """Auth 19 · case 15."""
    response = await lookup(client, cnpj=ALPHANUMERIC_CNPJ)

    assert response.status_code == 200
    assert response.json()["data"] == {
        "status": "not_supported",
        "corporate_name": None,
        "trade_name": None,
        "address": None,
    }
    assert brasilapi.urls == []
    assert await stored_lookups(db_session) == 0


async def test_unknown_body_field_is_422(client, brasilapi):
    """Auth 19 · case 16."""
    response = await lookup(client, extra_field=True)

    assert response.status_code == 422


async def test_response_is_never_cached(client, brasilapi):
    """Auth 19 · case 17."""
    response = await lookup(client)

    assert response.headers["cache-control"] == "no-store"


# --- limits --------------------------------------------------------------------------


async def test_eleventh_lookup_of_an_ip_is_unavailable(client, brasilapi, auth_logs):
    """Auth 19 · case 18."""
    for _ in range(10):
        assert (await lookup(client)).json()["data"]["status"] == "found"

    limited = await lookup(client)

    assert limited.json()["data"]["status"] == "unavailable"
    assert len(brasilapi.urls) == 10
    [record] = [r for r in auth_logs.records if r.getMessage() == "cnpj_lookup_limited"]
    assert (record.ip, record.reason) == ("203.0.113.7", "ip")
    assert CNPJ_DIGITS not in json.dumps({k: str(v) for k, v in vars(record).items()})

    other = await lookup(client, ip="198.51.100.20")
    assert other.json()["data"]["status"] == "found"


async def test_global_limit_blocks_every_ip(client, db_session, brasilapi, auth_logs):
    """Auth 19 · case 19."""
    now = datetime.now(UTC)
    db_session.add_all(
        CnpjLookup(ip=f"10.0.{i // 250}.{i % 250}", requested_at=now - timedelta(minutes=1))
        for i in range(300)
    )
    await db_session.flush()

    response = await lookup(client, ip="198.51.100.30")

    assert response.json()["data"]["status"] == "unavailable"
    assert brasilapi.urls == []
    [record] = [r for r in auth_logs.records if r.getMessage() == "cnpj_lookup_limited"]
    assert record.reason == "global"


async def test_old_lookups_are_deleted_and_no_cnpj_is_stored(client, db_session, brasilapi):
    """Auth 19 · case 20."""
    db_session.add(CnpjLookup(ip="10.0.0.1", requested_at=datetime.now(UTC) - timedelta(days=2)))
    await db_session.flush()

    await lookup(client)

    rows = (await db_session.execute(select(CnpjLookup))).scalars().all()
    assert [(row.ip, row.requested_at > datetime.now(UTC) - timedelta(minutes=5)) for row in rows] == [
        ("203.0.113.7", True)
    ]
    assert {column.name for column in CnpjLookup.__table__.columns} == {"id", "ip", "requested_at"}
