"""The pieces of the contract shared by the services behind public.py (kept apart so that services
importing each other do not form a cycle)."""

import uuid
from dataclasses import dataclass
from decimal import Decimal

from src.modules.inventory.database.model import StockOrigin


class InventoryContractError(Exception):
    """Misuse of the contract (unknown item, wrong kind, invalid quantities): a bug of the caller."""


@dataclass(frozen=True, slots=True)
class StockReference:
    """An opaque reference to the caller's document: the inventory stores it, never reads it."""

    origin: StockOrigin
    id: uuid.UUID
    code: str  # shown to the user, up to 30 characters


@dataclass(frozen=True, slots=True)
class StockShortage:
    item_id: uuid.UUID
    required: Decimal  # base unit, summed over the whole request
    available: Decimal  # base unit: the balance the posting found
