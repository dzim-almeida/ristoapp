"""Limits of the operational mode (operational agreement, decisions 3 to 5)."""

from datetime import timedelta

DEVICE_NAME_MAX_LENGTH = 60

# Pairing code: 6 characters without the ambiguous ones (0/O, 1/I/L), single use, 10 minutes
PAIRING_CODE_ALPHABET = "ABCDEFGHJKMNPQRSTUVWXYZ23456789"
PAIRING_CODE_LENGTH = 6
PAIRING_CODE_TTL = timedelta(minutes=10)
PAIRING_CODE_INPUT_MAX_LENGTH = 10  # before removing spaces and hyphens

# Wrong codes on the public pairing route (decision 4; Operational 01 decision 3)
PAIRING_WINDOW = timedelta(minutes=10)
PAIRING_IP_MAX_FAILURES = 10
PAIRING_GLOBAL_MAX_FAILURES = 200

DEVICE_TOKEN_PREFIX = "odt_"
DEVICE_TOKEN_BYTES = 32  # 256 bits (decision 5)
# Browsers cap cookie lifetime at 400 days; the token itself never expires on the server
DEVICE_COOKIE_MAX_AGE = 400 * 24 * 60 * 60
LAST_SEEN_INTERVAL = timedelta(minutes=5)  # Operational 01 decision 4

IP_MAX_LENGTH = 45  # IPv6 text form
EVENT_TYPE_MAX_LENGTH = 40

# PIN (decisions 24 and 25)
OPERATOR_MAX_FAILURES = 5  # wrong PINs in a row that block the cook
# First block, second in a row, and every one after
OPERATOR_BLOCK_DURATIONS = (timedelta(minutes=5), timedelta(minutes=15), timedelta(minutes=60))
DEVICE_PIN_MAX_FAILURES = 20
DEVICE_PIN_WINDOW = timedelta(minutes=10)
DEVICE_BLOCK_DURATION = timedelta(minutes=10)

# Device labels and movements (Operational 09)
LABEL_BATCH_MAX_OPERATIONS = 50  # readings, returns and leftovers written with one PIN (D2)
DEVICE_MOVEMENTS_WINDOW = timedelta(hours=12)  # count decision 126, provisional
