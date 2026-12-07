"""GET /dashboard/context (Dashboard 01 §6.4)."""

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.database.session import get_db
from src.core.schemas import SuccessResponse
from src.modules.dashboard.dependencies import AdminContext
from src.modules.dashboard.schemas.context import ContextOut
from src.modules.dashboard.services import context as context_service

router = APIRouter()


@router.get("/context", response_model=SuccessResponse[ContextOut])
async def read_context(ctx: AdminContext, session: AsyncSession = Depends(get_db)) -> SuccessResponse[ContextOut]:
    return SuccessResponse(data=await context_service.get_context(session, ctx))
