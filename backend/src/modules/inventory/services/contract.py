"""Exceptions shared by the services behind public.py (kept apart so that services importing
each other do not form a cycle)."""


class InventoryContractError(Exception):
    """Misuse of the contract (unknown item, wrong kind, invalid quantities): a bug of the caller."""
