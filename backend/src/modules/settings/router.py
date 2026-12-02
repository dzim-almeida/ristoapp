from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.database.session import get_db
from src.core.schemas import PaginatedResponse, PaginationParams, SuccessResponse
from src.modules.auth.public import AdminContext, CurrentContext
from src.modules.settings import company, service
from src.modules.settings.schema import (
    CompanyChangeOut,
    CompanyOut,
    ParameterHistoryItemOut,
    ParametersOut,
    PreferencesOut,
    UpdateCompanyRequest,
    UpdateParametersRequest,
    UpdatePreferencesRequest,
)

router = APIRouter(prefix="/api/v1/settings", tags=["settings"])


# --- preferences: any role -------------------------------------------------------------------


@router.get("/preferences", response_model=SuccessResponse[PreferencesOut])
async def get_preferences(
    ctx: CurrentContext, session: AsyncSession = Depends(get_db)
) -> SuccessResponse[PreferencesOut]:
    return SuccessResponse(data=await service.get_preferences(session, ctx))


@router.patch("/preferences", response_model=SuccessResponse[PreferencesOut])
async def update_preferences(
    data: UpdatePreferencesRequest, ctx: CurrentContext, session: AsyncSession = Depends(get_db)
) -> SuccessResponse[PreferencesOut]:
    return SuccessResponse(data=await service.update_preferences(session, ctx, data))


# --- operational parameters: admin -----------------------------------------------------------


@router.get("/parameters", response_model=SuccessResponse[ParametersOut])
async def get_parameters(
    ctx: AdminContext, session: AsyncSession = Depends(get_db)
) -> SuccessResponse[ParametersOut]:
    return SuccessResponse(data=await service.get_parameters_view(session, ctx))


@router.patch("/parameters", response_model=SuccessResponse[ParametersOut])
async def update_parameters(
    data: UpdateParametersRequest, ctx: AdminContext, session: AsyncSession = Depends(get_db)
) -> SuccessResponse[ParametersOut]:
    return SuccessResponse(data=await service.update_parameters(session, ctx, data))


@router.get("/parameters/history", response_model=PaginatedResponse[ParameterHistoryItemOut])
async def list_parameter_history(
    ctx: AdminContext,
    query: Annotated[PaginationParams, Query()],
    session: AsyncSession = Depends(get_db),
) -> PaginatedResponse[ParameterHistoryItemOut]:
    items, total = await service.list_history(session, ctx, query)
    return PaginatedResponse.build(items, total, query)


# --- company data: admin (Settings 02) -------------------------------------------------------


@router.get("/company", response_model=SuccessResponse[CompanyOut])
async def get_company(
    ctx: AdminContext, session: AsyncSession = Depends(get_db)
) -> SuccessResponse[CompanyOut]:
    return SuccessResponse(data=await company.get_company_view(session, ctx))


@router.patch("/company", response_model=SuccessResponse[CompanyOut])
async def update_company(
    data: UpdateCompanyRequest, ctx: AdminContext, session: AsyncSession = Depends(get_db)
) -> SuccessResponse[CompanyOut]:
    return SuccessResponse(data=await company.update_company(session, ctx, data))


@router.get("/company/history", response_model=PaginatedResponse[CompanyChangeOut])
async def list_company_history(
    ctx: AdminContext,
    query: Annotated[PaginationParams, Query()],
    session: AsyncSession = Depends(get_db),
) -> PaginatedResponse[CompanyChangeOut]:
    items, total = await company.list_company_history(session, ctx, query)
    return PaginatedResponse.build(items, total, query)
