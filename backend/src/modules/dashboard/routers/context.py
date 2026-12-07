"""GET /dashboard/context (Dashboard 01 §6.4)."""

from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.database.session import get_db
from src.core.schemas import SuccessResponse
from src.modules.dashboard.dependencies import AdminContext
from src.modules.dashboard.schemas.context import ContextOut
from src.modules.dashboard.schemas.period import PeriodQuery
from src.modules.dashboard.services import context

router = APIRouter()


@router.get("/context", response_model=SuccessResponse[ContextOut])
async def read_context(
    ctx: AdminContext, query: Annotated[PeriodQuery, Query()], session: AsyncSession = Depends(get_db)
) -> SuccessResponse[ContextOut]:
    return SuccessResponse(data=await context.get_context(session, ctx, query))
