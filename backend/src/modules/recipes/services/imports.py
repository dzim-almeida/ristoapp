"""Import of productions and dishes from the RistoApp workbook (Tech-spec 26). The file is read and
checked on every call and never stored (ADR-002 of the sales)."""

import asyncio
import hashlib
import json

from sqlalchemy.ext.asyncio import AsyncSession

from src.modules.auth.public import SecurityContext
from src.modules.recipes import errors
from src.modules.recipes.constants import IMPORT_MAX_BYTES
from src.modules.recipes.schemas.imports import ImportPreviewOut
from src.modules.recipes.services.import_plan import ImportPlan, build_plan
from src.modules.recipes.services.import_reader import read_import


async def _plan(session: AsyncSession, ctx: SecurityContext, data: bytes) -> tuple[ImportPlan, str]:
    """The checked file and its fingerprint."""
    if len(data) > IMPORT_MAX_BYTES:
        raise errors.import_file_too_large()
    rows = await asyncio.to_thread(read_import, data)  # CPU: off the event loop
    plan = await build_plan(session, ctx, rows)
    return plan, _fingerprint(data, plan)


def _fingerprint(data: bytes, plan: ImportPlan) -> str:
    """Changes with the file and with any registration that changes what would be saved (§6.11).
    Costs stay out: a purchase between the preview and the confirmation changes nothing here."""
    bodies = {str(planned.id): planned.payload.model_dump(mode="json") for planned in plan.recipes.values()}
    return hashlib.sha256(data + b"\0" + json.dumps(bodies, sort_keys=True).encode()).hexdigest()


async def preview(session: AsyncSession, ctx: SecurityContext, data: bytes) -> ImportPreviewOut:
    plan, file_hash = await _plan(session, ctx, data)
    return ImportPreviewOut(
        file_hash=file_hash,
        productions=plan.productions,
        dishes=plan.dishes,
        missing_items=plan.missing_items,
        unassigned=plan.unassigned,
    )
