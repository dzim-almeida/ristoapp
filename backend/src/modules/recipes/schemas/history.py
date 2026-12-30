"""Responses of the history of a recipe card (Tech-spec 32 §5)."""

import uuid
from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict

from src.modules.recipes.database.model import RecipeAuditAction


class RecipeHistoryEntryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    actor_name: str  # as it was then
    action: RecipeAuditAction
    changes: dict[str, Any] | None  # by field, "from" and "to" (§6.1); null on create and status
    created_at: datetime
