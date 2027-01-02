from datetime import timedelta
from enum import StrEnum

# Version of the Terms of Use and Privacy Policy in force. Change it whenever
# their text changes, so users who accepted an older version can be found.
TERMS_VERSION = "2026-09"

# Matches refresh_tokens.device_info (VARCHAR(255))
USER_AGENT_MAX_LENGTH = 255

# A token revoked less than this many seconds ago is treated as another tab
# that has just rotated it (409 REFRESH_RACE), not as a stolen token.
REFRESH_REUSE_GRACE_SECONDS = 30

# Temporary password issued by an admin to a new or reset employee (Spec 13 §5).
# Readable aloud and easy to type on a tablet: no 0/O nor 1/I/L.
TEMPORARY_PASSWORD_TTL_DAYS = 7
TEMPORARY_PASSWORD_ALPHABET = "ABCDEFGHJKMNPQRSTUVWXYZ23456789"
TEMPORARY_PASSWORD_GROUPS = 3
TEMPORARY_PASSWORD_GROUP_SIZE = 4

# Step token of the login while a temporary password is pending (Spec 14):
# time to think of a password and read the terms on a tablet.
CHALLENGE_TOKEN_TTL_MINUTES = 10

# Password reset by code, admins only (Auth 19; agreement 2.1, 2.2 and 3.5).
PASSWORD_RESET_CODE_LENGTH = 6
PASSWORD_RESET_CODE_TTL_MINUTES = 15
PASSWORD_RESET_MAX_FAILED_ATTEMPTS = 5  # mirrored by ck_password_reset_codes_failed_attempts_range
PASSWORD_RESET_MAX_CODES_PER_HOUR = 3

# Attempt limit of the login (Auth 25). A bucket allows LOGIN_MAX_ATTEMPTS inside LOGIN_WINDOW;
# the one that reaches the limit starts a block, longer each time.
LOGIN_MAX_ATTEMPTS = 10
LOGIN_WINDOW = timedelta(minutes=15)
LOCK_DURATIONS = tuple(timedelta(minutes=minutes) for minutes in (1, 5, 15, 60))  # the last repeats
LOCK_LEVEL_RESET = timedelta(hours=24)  # without an attempt: back to the first duration
THROTTLE_PURGE_BATCH = 100  # old buckets removed after each accepted password


class LoginStep(StrEnum):
    """`next_step` of the login response (Spec 14 §5)."""

    SESSION = "session"
    CHANGE_PASSWORD = "change_password"
