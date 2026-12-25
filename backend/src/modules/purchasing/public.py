"""Public contract of the purchasing module: only what main.py registers (Purchasing 20)."""

from src.modules.purchasing.services.item_replacement import purchasing_replacement

__all__ = ["purchasing_replacement"]
