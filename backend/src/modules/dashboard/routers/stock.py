"""GET /dashboard/stock (Dashboard 03 §4)."""

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.database.session import get_db
from src.core.schemas import SuccessResponse
from src.modules.dashboard.dependencies import AdminContext
from src.modules.dashboard.schemas.stock import StockOut
from src.modules.dashboard.services import stock

router = APIRouter()


@router.get("/stock", response_model=SuccessResponse[StockOut])
async def read_stock(ctx: AdminContext, session: AsyncSession = Depends(get_db)) -> SuccessResponse[StockOut]:
    return SuccessResponse(data=await stock.get_stock(session, ctx))
