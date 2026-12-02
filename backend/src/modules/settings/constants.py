"""Constants of the settings module: theme, operational parameters and their bounds."""

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from enum import StrEnum


class Theme(StrEnum):
    LIGHT = "light"
    DARK = "dark"
    SYSTEM = "system"


THEME_VALUES = ", ".join(f"'{theme.value}'" for theme in Theme)
DEFAULT_THEME = Theme.LIGHT


@dataclass(frozen=True, slots=True)
class OperationalParameters:
    """A set of operational parameters (Settings 01 §6.4). Exported by the public contract."""

    cmv_profitable_below: Decimal
    cmv_alert_above: Decimal
    margin_critical_below: Decimal
    margin_target_above: Decimal
    default_markup: Decimal
    critical_stock_percent: int
    expiring_soon_hours: int
    effective_from: datetime | None  # None: defaults, not confirmed yet


# Same values as the constants used today (recipes/constants.py lines 36-40,
# inventory/constants.py CRITICAL_RATIO and EXPIRING_SOON_HOURS): nothing changes on delivery.
DEFAULT_PARAMETERS = OperationalParameters(
    cmv_profitable_below=Decimal("28.00"),
    cmv_alert_above=Decimal("35.00"),
    margin_critical_below=Decimal("20.00"),
    margin_target_above=Decimal("40.00"),
    default_markup=Decimal("2.80"),
    critical_stock_percent=50,
    expiring_soon_hours=24,
    effective_from=None,
)

# Editable fields, in the order the screen and the history show them
PARAMETER_FIELDS = (
    "cmv_profitable_below",
    "cmv_alert_above",
    "margin_critical_below",
    "margin_target_above",
    "default_markup",
    "critical_stock_percent",
    "expiring_soon_hours",
)

PERCENT_MIN, PERCENT_MAX = Decimal("0.01"), Decimal("99.99")
MARKUP_MIN, MARKUP_MAX = Decimal("1.00"), Decimal("20.00")  # D5
CRITICAL_PERCENT_MIN, CRITICAL_PERCENT_MAX = 1, 99
EXPIRING_HOURS_MIN, EXPIRING_HOURS_MAX = 1, 720
REASON_MAX_LENGTH = 300

