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

# Public CNPJ lookup of the sign-up (Auth 19 §6.3): every lookup counts, whatever the result.
# The cost is the BrasilAPI quota, not a guessed secret, so a race over by one is accepted.
CNPJ_LOOKUP_WINDOW = timedelta(minutes=10)
CNPJ_LOOKUP_IP_MAX = 10  # per IP in the window
CNPJ_LOOKUP_GLOBAL_MAX = 300  # all IPs in the window: protects the BrasilAPI quota
CNPJ_LOOKUP_RETENTION = timedelta(days=1)


class LoginStep(StrEnum):
    """`next_step` of the login response (Spec 14 §5)."""

    SESSION = "session"
    CHANGE_PASSWORD = "change_password"
