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
