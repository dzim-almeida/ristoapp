import uuid
from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict

from src.modules.inventory.database.model import AuditAction, AuditEntityType


class HistoryEntryOut(BaseModel):
    """One audit entry of the item or of one of its packages (Inventory 04 §4.8)."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    entity_type: AuditEntityType
    entity_id: uuid.UUID
    entity_name: str
    action: AuditAction
    changes: dict[str, dict[str, Any]] | None  # {"field": {"from": ..., "to": ...}}
    actor_name: str
    created_at: datetime
