import uuid
from datetime import UTC, datetime, timedelta

import jwt
import pytest

from src.core.config import get_settings
from src.modules.auth.database.model import CompanyRole
from src.modules.auth.security.tokens import (
    ChallengePurpose,
    TokenError,
    create_access_token,
    create_challenge_token,
    decode_access_token,
    decode_challenge_token,
)

USER_ID = uuid.uuid4()
ISSUED_AT = datetime(2026, 10, 1, 12, 0, 0, tzinfo=UTC)


def challenge(**overrides) -> str:
    values = {
        "user_id": USER_ID,
        "purpose": ChallengePurpose.CHANGE_PASSWORD,
        "remember_me": True,
        "temporary_password_issued_at": ISSUED_AT,
    }
    return create_challenge_token(**{**values, **overrides})


def encode(key: str | None = None, drop: tuple[str, ...] = (), **overrides) -> str:
    """A challenge token built by hand, to reach the cases the factory never produces."""
    settings = get_settings()
    now = datetime.now(UTC)
    payload = {
        "sub": str(USER_ID),
        "type": "challenge",
        "purpose": "change_password",
        "rm": False,
        "tpi": int(ISSUED_AT.timestamp()),
        "iat": now,
        "exp": now + timedelta(minutes=10),
        **overrides,
    }
    for claim in drop:
        payload.pop(claim)
    return jwt.encode(payload, key or settings.SECRET_KEY, algorithm=settings.JWT_ALGORITHM)


def decode(token: str):
    return decode_challenge_token(token, purpose=ChallengePurpose.CHANGE_PASSWORD)


def test_challenge_token_round_trip():
    """Spec 14 · case 01."""
    claims = decode(challenge())

    assert claims.user_id == USER_ID
    assert claims.purpose is ChallengePurpose.CHANGE_PASSWORD
    assert claims.remember_me is True
    assert claims.temporary_password_issued_at == ISSUED_AT


def test_expired_challenge_token_is_rejected():
    """Spec 14 · case 02."""
    past = datetime.now(UTC) - timedelta(minutes=21)

    with pytest.raises(TokenError):
        decode(encode(iat=past, exp=past + timedelta(minutes=10)))


def test_challenge_token_of_another_purpose_is_rejected():
    """Spec 14 · case 03."""
    with pytest.raises(TokenError):
        decode(encode(purpose="select_company"))


def test_access_token_is_not_a_challenge_token():
    """Spec 14 · case 04."""
    access = create_access_token(
        user_id=USER_ID, company_id=uuid.uuid4(), role=CompanyRole.ADMIN, name="Carlos"
    )

    with pytest.raises(TokenError):
        decode(access)


def test_challenge_token_is_not_an_access_token():
    """Spec 14 · case 05."""
    with pytest.raises(TokenError):
        decode_access_token(challenge())


def test_challenge_token_without_tpi_is_rejected():
    """Spec 14 · case 06."""
    with pytest.raises(TokenError):
        decode(encode(drop=("tpi",)))


def test_challenge_token_signed_with_another_key_is_rejected():
    """Spec 14 · case 07."""
    with pytest.raises(TokenError):
        decode(encode(key="another-secret-key-0123456789-abcdefghijkl"))


def test_challenge_token_carries_no_company_role_nor_personal_data():
    """Spec 14 · case 08."""
    payload = jwt.decode(challenge(), options={"verify_signature": False})

    assert set(payload) == {"sub", "type", "purpose", "rm", "tpi", "iat", "exp"}
    assert payload["type"] == "challenge"
