"""GET /dashboard/count-history (Dashboard 13 §4)."""

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.database.session import get_db
from src.core.schemas import SuccessResponse
from src.modules.dashboard.dependencies import AdminContext
from src.modules.dashboard.schemas.history import CountHistoryOut
from src.modules.dashboard.services import history

router = APIRouter()


@router.get("/count-history", response_model=SuccessResponse[CountHistoryOut])
async def read_count_history(ctx: AdminContext, session: AsyncSession = Depends(get_db)) -> SuccessResponse[CountHistoryOut]:
    return SuccessResponse(data=await history.get_count_history(session, ctx))
