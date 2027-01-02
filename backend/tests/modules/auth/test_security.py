import re
import threading
import uuid
from datetime import UTC, datetime, timedelta

import jwt
import pytest
from fastapi import Request, Response

from src.core.config import get_settings
from src.modules.auth.database.model import CompanyRole
from src.modules.auth.security import password as password_module
from src.modules.auth.security.cookies import (
    clear_refresh_cookie,
    read_refresh_cookie,
    set_refresh_cookie,
)
from src.modules.auth.security.password import (
    hash_password,
    verify_dummy_password,
    verify_password,
)
from src.modules.auth.security.tokens import (
    AccessTokenClaims,
    TokenError,
    create_access_token,
    decode_access_token,
    generate_refresh_token,
    hash_refresh_token,
    refresh_token_expires_at,
)

USER_ID = uuid.uuid4()
COMPANY_ID = uuid.uuid4()


# --- password --------------------------------------------------------------


@pytest.mark.anyio
async def test_hash_password_uses_argon2id():
    """Spec 03 · case 01."""
    assert (await hash_password("senha-segura")).startswith("$argon2id$")


@pytest.mark.anyio
async def test_same_password_produces_different_hashes():
    """Spec 03 · case 02."""
    assert await hash_password("senha-segura") != await hash_password("senha-segura")


@pytest.mark.anyio
async def test_verify_password_accepts_the_right_password():
    """Spec 03 · case 03."""
    password_hash = await hash_password("senha-segura")

    assert await verify_password("senha-segura", password_hash) == (True, None)


@pytest.mark.anyio
async def test_verify_password_rejects_a_wrong_password():
    """Spec 03 · case 04."""
    password_hash = await hash_password("senha-segura")

    assert await verify_password("senha-errada", password_hash) == (False, None)


@pytest.mark.anyio
async def test_verify_dummy_password_returns_none():
    """Spec 03 · case 05."""
    assert await verify_dummy_password("qualquer-senha") is None


@pytest.mark.anyio
async def test_password_hashing_runs_outside_the_event_loop_thread(monkeypatch):
    loop_thread = threading.get_ident()
    threads: list[int] = []

    def recording(func):
        def wrapper(*args):
            threads.append(threading.get_ident())
            return func(*args)

        return wrapper

    monkeypatch.setattr(password_module, "_hash", recording(password_module._hash))
    monkeypatch.setattr(
        password_module, "_verify_and_update", recording(password_module._verify_and_update)
    )

    password_hash = await hash_password("senha-segura")
    await verify_password("senha-segura", password_hash)
    await verify_dummy_password("senha-segura")

    assert len(threads) >= 3
    assert loop_thread not in threads


# --- access token ----------------------------------------------------------


def _payload(**overrides) -> dict:
    now = datetime.now(UTC)
    payload = {
        "sub": str(USER_ID),
        "cid": str(COMPANY_ID),
        "role": "admin",
        "name": "Carlos Almeida",
        "type": "access",
        "iat": now,
        "exp": now + timedelta(minutes=15),
    }
    payload.update(overrides)
    return {k: v for k, v in payload.items() if v is not None}


def _encode(payload: dict, key: str | None = None, algorithm: str = "HS256") -> str:
    return jwt.encode(payload, key or get_settings().SECRET_KEY, algorithm=algorithm)


def test_access_token_round_trip():
    """Spec 03 · case 06."""
    token = create_access_token(
        user_id=USER_ID, company_id=COMPANY_ID, role=CompanyRole.STOCKIST, name="Ana"
    )

    assert decode_access_token(token) == AccessTokenClaims(
        user_id=USER_ID, company_id=COMPANY_ID, role=CompanyRole.STOCKIST, name="Ana"
    )


def test_access_token_has_exactly_the_rfc_claims():
    token = create_access_token(
        user_id=USER_ID, company_id=COMPANY_ID, role=CompanyRole.ADMIN, name="Ana"
    )
    payload = jwt.decode(token, options={"verify_signature": False})

    assert set(payload) == {"sub", "cid", "role", "name", "type", "iat", "exp"}
    assert payload["type"] == "access"
    assert payload["exp"] - payload["iat"] == 15 * 60


@pytest.mark.parametrize(
    "token",
    [
        pytest.param(
            _encode(_payload(iat=datetime.now(UTC) - timedelta(hours=1),
                             exp=datetime.now(UTC) - timedelta(minutes=5))),
            id="case-07-expired",
        ),
        pytest.param(
            _encode(_payload(), key="another-secret-key-with-32-characters!!"),
            id="case-08-other-key",
        ),
        pytest.param(jwt.encode(_payload(), None, algorithm="none"), id="case-09-alg-none"),
        pytest.param(_encode(_payload(cid=None)), id="case-10-missing-cid"),
        pytest.param(_encode(_payload(type="refresh")), id="case-11-refresh-type"),
        pytest.param(_encode(_payload(role="manager")), id="case-12-unknown-role"),
        pytest.param(_encode(_payload(sub="not-a-uuid")), id="case-13-invalid-sub"),
        pytest.param("abc", id="case-14-garbage"),
        pytest.param(_encode(_payload(), algorithm="HS512"), id="other-algorithm"),
    ],
)
def test_decode_access_token_rejects_invalid_tokens(token):
    """Spec 03 · cases 07 to 14."""
    with pytest.raises(TokenError):
        decode_access_token(token)


# --- refresh token ---------------------------------------------------------


def test_generate_refresh_token_is_random():
    """Spec 03 · case 15."""
    first_raw, first_hash = generate_refresh_token()
    second_raw, second_hash = generate_refresh_token()

    assert first_raw != second_raw
    assert first_hash != second_hash
    assert len(first_raw) == 64
    assert re.fullmatch(r"[0-9a-f]{64}", first_hash)


def test_hash_refresh_token_matches_generated_hash():
    """Spec 03 · case 16."""
    raw, token_hash = generate_refresh_token()

    assert hash_refresh_token(raw) == token_hash


@pytest.mark.parametrize(
    ("persistent", "days"),
    [(True, 30), (False, 7)],  # cases 17 and 18
)
def test_refresh_token_expiration_depends_on_remember_me(persistent, days):
    """Spec 03 · cases 17, 18."""
    expected = datetime.now(UTC) + timedelta(days=days)

    expires_at = refresh_token_expires_at(persistent=persistent, session_started_at=datetime.now(UTC))

    assert abs(expires_at - expected) < timedelta(seconds=5)


# --- cookie ----------------------------------------------------------------


def _set_cookie_header(response: Response) -> str:
    headers = [v.decode() for k, v in response.raw_headers if k == b"set-cookie"]
    assert len(headers) == 1
    return headers[0]


def _attributes(header: str) -> dict[str, str]:
    parts = [p.strip() for p in header.split(";")[1:]]
    return {p.split("=", 1)[0].lower(): (p.split("=", 1)[1] if "=" in p else "") for p in parts}


def test_persistent_cookie_has_max_age():
    """Spec 03 · case 19."""
    response = Response()

    set_refresh_cookie(
        response, "raw", persistent=True, expires_at=refresh_token_expires_at(persistent=True, session_started_at=datetime.now(UTC))
    )

    header = _set_cookie_header(response)
    attributes = _attributes(header)
    assert header.startswith("refresh_token=raw;")
    assert abs(int(attributes["max-age"]) - 30 * 24 * 3600) <= 5
    assert "expires" in attributes
    assert "httponly" in attributes
    assert attributes["path"] == "/api/v1/auth"
    assert attributes["samesite"] == "lax"


def test_session_cookie_has_no_max_age_nor_expires():
    """Spec 03 · case 20."""
    response = Response()

    set_refresh_cookie(
        response, "raw", persistent=False, expires_at=refresh_token_expires_at(persistent=False, session_started_at=datetime.now(UTC))
    )

    attributes = _attributes(_set_cookie_header(response))
    assert "max-age" not in attributes
    assert "expires" not in attributes
    assert "httponly" in attributes


def test_clear_refresh_cookie_expires_it_with_the_same_attributes():
    """Spec 03 · case 21."""
    written, cleared = Response(), Response()
    set_refresh_cookie(
        written, "raw", persistent=True, expires_at=refresh_token_expires_at(persistent=True, session_started_at=datetime.now(UTC))
    )

    clear_refresh_cookie(cleared)

    header = _set_cookie_header(cleared)
    attributes, original = _attributes(header), _attributes(_set_cookie_header(written))
    assert header.startswith("refresh_token=")
    assert attributes["max-age"] == "0"
    for name in ("path", "samesite", "httponly"):
        assert attributes[name] == original[name]
    assert ("secure" in attributes) == ("secure" in original)


def _request(cookie: str | None = None) -> Request:
    headers = [(b"cookie", cookie.encode())] if cookie else []
    return Request({"type": "http", "method": "POST", "path": "/", "headers": headers})


def test_read_refresh_cookie_returns_none_without_cookie():
    """Spec 03 · case 22."""
    assert read_refresh_cookie(_request()) is None


def test_read_refresh_cookie_returns_the_raw_token():
    assert read_refresh_cookie(_request("refresh_token=abc123")) == "abc123"
