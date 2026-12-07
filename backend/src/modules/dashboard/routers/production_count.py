"""GET /dashboard/production-count (Dashboard 05 §4)."""

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.database.session import get_db
from src.core.schemas import SuccessResponse
from src.modules.dashboard.dependencies import AdminContext
from src.modules.dashboard.schemas.production_count import ProductionCountOut
from src.modules.dashboard.services import production_count

router = APIRouter()


@router.get("/production-count", response_model=SuccessResponse[ProductionCountOut], response_model_by_alias=True)
async def read_production_count(ctx: AdminContext, session: AsyncSession = Depends(get_db)) -> SuccessResponse[ProductionCountOut]:
    return SuccessResponse(data=await production_count.get_production_count(session, ctx))
