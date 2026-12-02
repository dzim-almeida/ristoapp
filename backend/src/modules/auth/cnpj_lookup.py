"""Company data by CNPJ from BrasilAPI for the public sign-up (Auth 19; settings decision 31).

External failures never become HTTP errors: the result says 'unavailable' and the person
fills the form by hand. The looked-up CNPJ is neither stored nor logged (Auth 19 D4).
"""

import asyncio
import logging
from datetime import UTC, datetime
from typing import Any

import httpx
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.config import get_settings
from src.core.validators.address import BRAZIL_STATES, is_valid_zip_code, normalize_zip_code
from src.modules.auth.constants import (
    CNPJ_LOOKUP_GLOBAL_MAX,
    CNPJ_LOOKUP_IP_MAX,
    CNPJ_LOOKUP_RETENTION,
    CNPJ_LOOKUP_WINDOW,
)
from src.modules.auth.database import repository
from src.modules.auth.database.model import CnpjLookup
from src.modules.auth.schema import CnpjLookupAddressOut, CnpjLookupOut, CnpjLookupStatus

logger = logging.getLogger(__name__)

# Column sizes of companies (Auth 18): a longer value would be refused on the sign-up
CORPORATE_NAME_MAX = 200
TRADE_NAME_MAX = 150
ADDRESS_MAX = {"street": 150, "number": 20, "complement": 100, "district": 100, "city": 100}

NOT_FOUND_STATUSES = {400, 404}


def _text(data: dict[str, Any], key: str) -> str | None:
    value = data.get(key)
    if value is None:
        return None
    text = str(value).strip()
    return text or None


def _bounded(value: str | None, limit: int) -> str | None:
    return value if value is not None and len(value) <= limit else None


def _street(data: dict[str, Any]) -> str | None:
    street = _text(data, "logradouro")
    kind = _text(data, "descricao_tipo_de_logradouro")
    if street is None or kind is None or street.upper().startswith(f"{kind.upper()} "):
        return street
    return f"{kind} {street}"


def _address(data: dict[str, Any]) -> CnpjLookupAddressOut | None:
    """All or nothing, as the companies address (Auth 18 D2)."""
    cep = data.get("cep")
    # A numeric CEP loses its leading zero (e.g. 1310100 for 01310-100)
    zip_code = f"{cep:08d}" if isinstance(cep, int) else normalize_zip_code(_text(data, "cep") or "")
    state = (_text(data, "uf") or "").upper()
    parts = {
        "street": _street(data),
        "number": _text(data, "numero") or "S/N",
        "complement": _text(data, "complemento"),
        "district": _text(data, "bairro"),
        "city": _text(data, "municipio"),
    }
    if not is_valid_zip_code(zip_code) or state not in BRAZIL_STATES:
        return None
    for name, value in parts.items():
        if value is None and name != "complement":
            return None
        if value is not None and len(value) > ADDRESS_MAX[name]:
            return None
    return CnpjLookupAddressOut(zip_code=zip_code, state=state, **parts)


def _convert(data: Any) -> CnpjLookupOut:
    if not isinstance(data, dict) or _text(data, "razao_social") is None:
        return CnpjLookupOut(status=CnpjLookupStatus.UNAVAILABLE)  # outside the expected format
    return CnpjLookupOut(
        status=CnpjLookupStatus.FOUND,
        corporate_name=_bounded(_text(data, "razao_social"), CORPORATE_NAME_MAX),
        trade_name=_bounded(_text(data, "nome_fantasia"), TRADE_NAME_MAX),
        address=_address(data),
    )


async def fetch_company_data(client: httpx.AsyncClient, cnpj: str) -> CnpjLookupOut:
    """Calls BrasilAPI. Never raises for an external failure: the result says 'unavailable'."""
    settings = get_settings()
    try:
        # The client timeout covers each network phase; this deadline bounds the whole call
        async with asyncio.timeout(settings.CNPJ_LOOKUP_TIMEOUT_SECONDS):
            response = await client.get(f"{settings.CNPJ_LOOKUP_URL}/{cnpj}")
    except (TimeoutError, httpx.HTTPError):
        return CnpjLookupOut(status=CnpjLookupStatus.UNAVAILABLE)

    if response.status_code in NOT_FOUND_STATUSES:
        return CnpjLookupOut(status=CnpjLookupStatus.NOT_FOUND)
    if response.status_code != 200:
        return CnpjLookupOut(status=CnpjLookupStatus.UNAVAILABLE)
    try:
        data = response.json()
    except ValueError:
        return CnpjLookupOut(status=CnpjLookupStatus.UNAVAILABLE)
    return _convert(data)


async def lookup_cnpj(
    session: AsyncSession, client: httpx.AsyncClient, *, ip: str, cnpj: str
) -> CnpjLookupOut:
    """Rate-limited lookup (Auth 19 §6.3). `cnpj` arrives normalized by the CNPJ type."""
    if not cnpj.isdigit():
        return CnpjLookupOut(status=CnpjLookupStatus.NOT_SUPPORTED)  # BrasilAPI is numeric only

    now = datetime.now(UTC)
    since = now - CNPJ_LOOKUP_WINDOW
    reason = None
    if await repository.count_cnpj_lookups(session, since=since, ip=ip) >= CNPJ_LOOKUP_IP_MAX:
        reason = "ip"
    elif await repository.count_cnpj_lookups(session, since=since) >= CNPJ_LOOKUP_GLOBAL_MAX:
        reason = "global"
    if reason is not None:
        logger.warning("cnpj_lookup_limited", extra={"ip": ip, "reason": reason})
        return CnpjLookupOut(status=CnpjLookupStatus.UNAVAILABLE)

    await repository.add_cnpj_lookup(session, CnpjLookup(ip=ip, requested_at=now))
    await repository.delete_cnpj_lookups_before(session, now - CNPJ_LOOKUP_RETENTION)
    # Commit before the external call: no connection is held during the BrasilAPI wait (D5)
    await session.commit()

    return await fetch_company_data(client, cnpj)
