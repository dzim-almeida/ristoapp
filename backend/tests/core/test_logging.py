import logging
import sys
import uuid
from datetime import UTC, datetime
from pathlib import Path

import pytest

from src.core.logging import LOGGING_CONFIG, ExtraFormatter, setup_logging


def test_team_events_go_to_their_own_log():
    """Team 01 pending item: team_member_* (info) reached no handler before."""
    setup_logging()
    logger = logging.getLogger("src.modules.team")

    files = [Path(h.baseFilename).name for h in logger.handlers if isinstance(h, logging.FileHandler)]
    assert files == ["team.log"]
    assert logger.level == logging.INFO
    # Like auth: its own file and the console, without repeating in the root handlers
    assert logger.propagate is False


def make_record(extra: dict[str, object] | None = None, *, msg: str = "some_event", exc_info=None) -> logging.LogRecord:
    """The record `logger.warning(msg, extra=...)` would build, without writing to any log file."""
    return logging.getLogger("src.modules.auth.service").makeRecord(
        "src.modules.auth.service", logging.WARNING, __file__, 1, msg, (), exc_info, extra=extra
    )


def format_line(extra: dict[str, object] | None = None, **kwargs) -> str:
    return ExtraFormatter("%(message)s").format(make_record(extra, **kwargs))


def test_extra_fields_follow_the_message_in_alphabetical_order():
    """Auth 23 · case 01."""
    line = format_line({"user_id": "u1", "attempts": 3, "member_id": "m1"})

    assert line == 'some_event | attempts=3 member_id="m1" user_id="u1"'


@pytest.mark.parametrize(
    "key",
    [
        "password",
        "token",
        "secret",
        "code",
        "pin",
        "cookie",
        "authorization",
        "hash",
        "email",
        "phone",
        "cnpj",
        "document",
        "reset_code",
        "temporary_password",
        "password_hash",
        "Password",
        "RESET_CODE",
        "Authorization",
    ],
)
def test_sensitive_key_is_redacted(key):
    """Auth 23 · case 03."""
    line = format_line({key: "s3cr3t-value"})

    assert line == f'some_event | {key}="[redacted]"'


@pytest.mark.parametrize(
    "key", ["token_id", "user_id", "member_id", "attempts", "account", "error", "client_ip", "device_info", "spin"]
)
def test_key_that_only_resembles_a_sensitive_one_is_written(key):
    """Auth 23 · case 04."""
    line = format_line({key: "visible"})

    assert line == f'some_event | {key}="visible"'


@pytest.mark.parametrize("separator", ["\n", "\r", "\r\n", "\x00", "\x0b", "\x0c", "\x1b", "\x7f", "\x85", "\u2028", "\u2029"])
def test_control_character_in_a_value_keeps_one_line(separator):
    """Auth 23 · case 05: `device_info` and `client_ip` come from the client."""
    line = format_line({"device_info": f"a{separator}b"})

    assert line.splitlines() == [line]
    assert separator not in line


def test_long_value_is_cut_at_300_characters():
    """Auth 23 · case 06."""
    line = format_line({"device_info": "x" * 1000})

    assert line == 'some_event | device_info="' + "x" * 299


def test_uuid_and_datetime_are_written():
    """Auth 23 · case 07."""
    user_id = uuid.UUID("11111111-2222-3333-4444-555555555555")
    seen_at = datetime(2027, 1, 2, 10, 30, tzinfo=UTC)

    line = format_line({"user_id": user_id, "seen_at": seen_at})

    assert line == f'some_event | seen_at="2027-01-02 10:30:00+00:00" user_id="{user_id}"'


class _BrokenText:
    def __str__(self) -> str:
        raise RuntimeError("cannot be written")


def _circular_list() -> list:
    values: list = []
    values.append(values)
    return values


@pytest.mark.parametrize(
    "value",
    [_circular_list(), {uuid.UUID(int=1): "x"}, _BrokenText()],
    ids=["circular", "non-text-dict-key", "broken-str"],
)
def test_value_that_cannot_be_serialized_does_not_lose_the_line(value):
    """Auth 23: a bad value never takes down the log line nor the request."""
    line = format_line({"detail": value, "user_id": "u1"})

    assert line == 'some_event | detail="[unserializable]" user_id="u1"'


OLD_FORMATS = {
    "pattern": "%(asctime)s - %(levelname)s - [%(name)s] - %(message)s",
    "details": "%(asctime)s - %(levelname)s - [%(name)s] (%(filename)s:%(lineno)d) - %(message)s",
}


def configured_handlers() -> dict[str, logging.Handler]:
    setup_logging()
    loggers = [logging.getLogger(), *(logging.getLogger(name) for name in LOGGING_CONFIG["loggers"])]
    # By name: pytest adds its own capture handlers to the root logger
    return {h.name: h for logger in loggers for h in logger.handlers if h.name in LOGGING_CONFIG["handlers"]}


@pytest.mark.parametrize("handler_name", list(LOGGING_CONFIG["handlers"]))
def test_configured_handler_uses_the_extra_formatter(handler_name):
    """Auth 23 · case 09."""
    handler = configured_handlers()[handler_name]

    assert isinstance(handler.formatter, ExtraFormatter)


@pytest.mark.parametrize("handler_name", list(LOGGING_CONFIG["handlers"]))
def test_line_without_extra_is_the_same_as_before(handler_name):
    """Auth 23 · case 02."""
    old_format = OLD_FORMATS[LOGGING_CONFIG["handlers"][handler_name]["formatter"]]
    record = make_record(msg="plain message")

    assert configured_handlers()[handler_name].format(record) == logging.Formatter(old_format).format(record)


def test_fields_come_before_the_traceback():
    """Auth 23 · case 08."""
    try:
        raise ValueError("boom")
    except ValueError:
        exc_info = sys.exc_info()

    lines = format_line({"user_id": "u1"}, exc_info=exc_info).splitlines()

    assert lines[:2] == ['some_event | user_id="u1"', "Traceback (most recent call last):"]
    assert lines[-1] == "ValueError: boom"


@pytest.mark.parametrize("handler_name", ["console", "auth_file"])
def test_refresh_token_reuse_line_carries_who_and_from_where(handler_name):
    """Auth 23 · acceptance: the fields of the real event, through the configured handlers."""
    record = make_record(
        {"user_id": "user-1", "token_id": "token-1", "device_info": "Mozilla/5.0", "client_ip": "203.0.113.7"},
        msg="refresh_token_reuse_detected",
    )

    line = configured_handlers()[handler_name].format(record)

    assert line.endswith(
        'refresh_token_reuse_detected | client_ip="203.0.113.7" device_info="Mozilla/5.0" '
        'token_id="token-1" user_id="user-1"'
    )
