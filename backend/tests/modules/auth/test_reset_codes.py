"""Auth 19: reset codes (generation and HMAC) and the reset step token."""

import re
import uuid
from datetime import UTC, datetime, timedelta

import jwt
import pytest

from src.core.config import get_settings
from src.modules.auth.database.model import CompanyRole
from src.modules.auth.security.reset_codes import generate_reset_code, hash_reset_code, reset_codes_match
from src.modules.auth.security.tokens import (
    ChallengePurpose,
    TokenError,
    create_access_token,
    create_challenge_token,
    create_reset_challenge_token,
    decode_challenge_token,
    decode_reset_challenge_token,
)

USER_ID = uuid.uuid4()
RESET_ID = uuid.uuid4()


def test_generated_codes_always_have_six_digits():
    """Auth 19 · case 31."""
    codes = [generate_reset_code() for _ in range(1000)]

    assert all(re.fullmatch(r"\d{6}", code) for code in codes)
    assert re.fullmatch(r"\d{6}", "004217")  # leading zeros are a valid code


def test_hash_is_stable_per_pair_and_differs_per_user():
    """Auth 19 · case 32."""
    other = uuid.uuid4()

    assert hash_reset_code(USER_ID, "123456") == hash_reset_code(USER_ID, "123456")
    assert hash_reset_code(USER_ID, "123456") != hash_reset_code(other, "123456")
    assert re.fullmatch(r"[0-9a-f]{64}", hash_reset_code(USER_ID, "123456"))


def test_match_rejects_a_wrong_code():
    """Auth 19 · case 33."""
    stored = hash_reset_code(USER_ID, "123456")

    assert reset_codes_match(stored, USER_ID, "123456") is True
    assert reset_codes_match(stored, USER_ID, "654321") is False
    assert reset_codes_match(stored, uuid.uuid4(), "123456") is False


def test_reset_token_round_trip():
    """Auth 19 · case 34."""
    claims = decode_reset_challenge_token(create_reset_challenge_token(user_id=USER_ID, reset_id=RESET_ID))

    assert (claims.user_id, claims.reset_id) == (USER_ID, RESET_ID)


def test_reset_token_is_not_a_first_access_step_token():
    """Auth 19 · case 35."""
    token = create_reset_challenge_token(user_id=USER_ID, reset_id=RESET_ID)

    with pytest.raises(TokenError):
        decode_challenge_token(token, purpose=ChallengePurpose.CHANGE_PASSWORD)


def test_first_access_step_token_is_not_a_reset_token():
    """Auth 19 · case 36."""
    token = create_challenge_token(
        user_id=USER_ID,
        purpose=ChallengePurpose.CHANGE_PASSWORD,
        remember_me=False,
        temporary_password_issued_at=datetime(2026, 10, 1, tzinfo=UTC),
    )

    with pytest.raises(TokenError):
        decode_reset_challenge_token(token)


def test_access_token_is_not_a_reset_token():
    """Auth 19 · case 37."""
    token = create_access_token(user_id=USER_ID, company_id=uuid.uuid4(), role=CompanyRole.ADMIN, name="Ana")

    with pytest.raises(TokenError):
        decode_reset_challenge_token(token)


def test_reset_token_with_the_first_access_purpose_is_refused():
    """Auth 19 §6.4: the purpose is checked even with every reset claim present."""
    settings = get_settings()
    now = datetime.now(UTC)
    token = jwt.encode(
        {
            "sub": str(USER_ID),
            "type": "challenge",
            "purpose": "change_password",
            "rid": str(RESET_ID),
            "iat": now,
            "exp": now + timedelta(minutes=10),
        },
        settings.SECRET_KEY,
        algorithm=settings.JWT_ALGORITHM,
    )

    with pytest.raises(TokenError):
        decode_reset_challenge_token(token)
