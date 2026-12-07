"""GET /dashboard/sales-menu (Dashboard 04 §4)."""

from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.database.session import get_db
from src.core.schemas import SuccessResponse
from src.modules.dashboard.dependencies import AdminContext
from src.modules.dashboard.schemas.sales_menu import SalesMenuOut, SalesMenuQuery
from src.modules.dashboard.services import sales_menu

router = APIRouter()


@router.get("/sales-menu", response_model=SuccessResponse[SalesMenuOut])
async def read_sales_menu(
    ctx: AdminContext, query: Annotated[SalesMenuQuery, Query()], session: AsyncSession = Depends(get_db)
) -> SuccessResponse[SalesMenuOut]:
    return SuccessResponse(data=await sales_menu.get_sales_menu(session, ctx, query))
