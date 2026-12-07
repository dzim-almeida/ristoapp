"""GET /dashboard/financial (Dashboard 02 §4)."""

from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.database.session import get_db
from src.core.schemas import SuccessResponse
from src.modules.dashboard.dependencies import AdminContext
from src.modules.dashboard.schemas.financial import FinancialOut, FinancialQuery
from src.modules.dashboard.services import financial

router = APIRouter()


@router.get("/financial", response_model=SuccessResponse[FinancialOut])
async def read_financial(
    ctx: AdminContext, query: Annotated[FinancialQuery, Query()], session: AsyncSession = Depends(get_db)
) -> SuccessResponse[FinancialOut]:
    return SuccessResponse(data=await financial.get_financial(session, ctx, query))
