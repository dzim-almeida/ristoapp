import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.database.session import get_db
from src.core.schemas import PaginatedResponse, PaginationParams, SuccessResponse
from src.modules.auth.public import AdminContext, CurrentContext
from src.modules.settings import company, notifications, service
from src.modules.settings.dependencies import NotifiedContext
from src.modules.settings.schema import (
    ListNotificationsQuery,
    NotificationOut,
    NotificationPreferenceOut,
    NotificationSummaryOut,
    ReadAllOut,
    UpdateNotificationPreferencesRequest,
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


# --- notifications: admin and stockist (Settings 03) -----------------------------------------


@router.get("/notifications", response_model=PaginatedResponse[NotificationOut])
async def list_notifications(
    ctx: NotifiedContext,
    query: Annotated[ListNotificationsQuery, Query()],
    session: AsyncSession = Depends(get_db),
) -> PaginatedResponse[NotificationOut]:
    items, total = await notifications.list_notifications(session, ctx, query)
    return PaginatedResponse.build(items, total, query)


# Fixed paths before /notifications/{notification_id}
@router.get("/notifications/summary", response_model=SuccessResponse[NotificationSummaryOut])
async def get_notifications_summary(
    ctx: NotifiedContext, session: AsyncSession = Depends(get_db)
) -> SuccessResponse[NotificationSummaryOut]:
    return SuccessResponse(data=await notifications.get_summary(session, ctx))


@router.post("/notifications/read-all", response_model=SuccessResponse[ReadAllOut])
async def mark_all_notifications_read(
    ctx: NotifiedContext, session: AsyncSession = Depends(get_db)
) -> SuccessResponse[ReadAllOut]:
    return SuccessResponse(data=ReadAllOut(updated=await notifications.mark_all_read(session, ctx)))


@router.post("/notifications/{notification_id}/read", response_model=SuccessResponse[NotificationOut])
async def mark_notification_read(
    notification_id: uuid.UUID, ctx: NotifiedContext, session: AsyncSession = Depends(get_db)
) -> SuccessResponse[NotificationOut]:
    return SuccessResponse(data=await notifications.mark_read(session, ctx, notification_id))


@router.get("/notification-preferences", response_model=SuccessResponse[list[NotificationPreferenceOut]])
async def get_notification_preferences(
    ctx: NotifiedContext, session: AsyncSession = Depends(get_db)
) -> SuccessResponse[list[NotificationPreferenceOut]]:
    return SuccessResponse(data=await notifications.get_preferences(session, ctx))


@router.patch("/notification-preferences", response_model=SuccessResponse[list[NotificationPreferenceOut]])
async def update_notification_preferences(
    data: UpdateNotificationPreferencesRequest, ctx: NotifiedContext, session: AsyncSession = Depends(get_db)
) -> SuccessResponse[list[NotificationPreferenceOut]]:
    return SuccessResponse(data=await notifications.update_preferences(session, ctx, data))
