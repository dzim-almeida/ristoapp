"""Public contract of the operational module.

No module imports the operational module today: it calls the other modules' public.py, never
the other way round. Rules for this file: expose functions and types, never ORM models;
functions exposed here never commit the caller's session. The one exception is by design:
verify_operator_pin commits the counter session it receives (decision 14), never the caller's.
"""

from src.modules.operational.dependencies import DeviceContext, get_operational_device
from src.modules.operational.services.devices import OperationalDeviceContext
from src.modules.operational.services.pins import ValidatedOperator, get_valid_operator, verify_operator_pin

__all__ = [
    # Device (Operational 01)
    "DeviceContext",
    "OperationalDeviceContext",
    "get_operational_device",
    # PIN (Operational 02)
    "ValidatedOperator",
    "get_valid_operator",
    "verify_operator_pin",
]
