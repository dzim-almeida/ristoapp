import re
from datetime import UTC, datetime, timedelta

from pydantic import TypeAdapter

from src.core.validators.types import Password
from src.modules.auth.security.password import (
    generate_temporary_password,
    temporary_password_expires_at,
)

FORMAT = re.compile(r"^[A-HJKMNP-Z2-9]{4}(-[A-HJKMNP-Z2-9]{4}){2}$")


def test_temporary_passwords_follow_the_readable_format():
    """Spec 13 · case 07."""
    passwords = [generate_temporary_password() for _ in range(1000)]

    assert all(FORMAT.match(p) for p in passwords)


def test_temporary_passwords_do_not_repeat():
    """Spec 13 · case 08."""
    passwords = [generate_temporary_password() for _ in range(1000)]

    assert len(set(passwords)) == 1000


def test_temporary_password_passes_the_password_policy():
    """Spec 13 · case 09."""
    password = generate_temporary_password()

    assert TypeAdapter(Password).validate_python(password) == password


def test_temporary_password_expires_in_seven_days():
    """Spec 13 · case 10."""
    now = datetime(2026, 10, 1, 12, 0, tzinfo=UTC)

    assert temporary_password_expires_at(now) == now + timedelta(days=7)
