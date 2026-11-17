import uuid

from fastapi import APIRouter, Depends, Request, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.database.session import get_db
from src.core.schemas import SuccessResponse
from src.modules.auth.public import AdminContext, CurrentContext, verify_origin
from src.modules.operational import security
from src.modules.operational.dependencies import CounterSession, DeviceContext
from src.modules.operational.schemas import (
    CurrentDeviceOut,
    DeviceCreatedOut,
    DeviceCreateRequest,
    DeviceOut,
    PairedDeviceOut,
    PairingCodeOut,
    PairRequest,
    PinSetOut,
    PinSetRequest,
    SecurityAlertOut,
)
from src.modules.operational.services import devices, pins

router = APIRouter(prefix="/api/v1/operational", tags=["operational"])


# --- admin (Operational 01 §4) ---------------------------------------------------------------------


@router.post("/devices", status_code=status.HTTP_201_CREATED, response_model=SuccessResponse[DeviceCreatedOut])
async def create_device(
    ctx: AdminContext, payload: DeviceCreateRequest, session: AsyncSession = Depends(get_db)
) -> SuccessResponse[DeviceCreatedOut]:
    return SuccessResponse(data=await devices.create_device(session, ctx, payload))


@router.get("/devices", response_model=SuccessResponse[list[DeviceOut]])
async def list_devices(ctx: AdminContext, session: AsyncSession = Depends(get_db)) -> SuccessResponse[list[DeviceOut]]:
    return SuccessResponse(data=await devices.list_devices(session, ctx))


@router.get("/devices/alerts", response_model=SuccessResponse[list[SecurityAlertOut]])
async def list_alerts(ctx: AdminContext, session: AsyncSession = Depends(get_db)) -> SuccessResponse[list[SecurityAlertOut]]:
    """Device and cook blocks of the last 7 days, newest first (Operational 02; decision 26)."""
    return SuccessResponse(data=await pins.list_alerts(session, ctx))


@router.post(
    "/devices/{device_id}/pairing-code",
    status_code=status.HTTP_201_CREATED,
    response_model=SuccessResponse[PairingCodeOut],
)
async def issue_pairing_code(
    ctx: AdminContext, device_id: uuid.UUID, session: AsyncSession = Depends(get_db)
) -> SuccessResponse[PairingCodeOut]:
    return SuccessResponse(data=await devices.issue_pairing_code(session, ctx, device_id))


@router.post("/devices/{device_id}/revoke", response_model=SuccessResponse[DeviceOut])
async def revoke_device(
    ctx: AdminContext, device_id: uuid.UUID, session: AsyncSession = Depends(get_db)
) -> SuccessResponse[DeviceOut]:
    return SuccessResponse(data=await devices.revoke_device(session, ctx, device_id))


# --- the device (no user session) -------------------------------------------------------------------


@router.post("/pair", response_model=SuccessResponse[PairedDeviceOut], dependencies=[Depends(verify_origin)])
async def pair(
    payload: PairRequest,
    request: Request,
    response: Response,
    counter_session: CounterSession,
    session: AsyncSession = Depends(get_db),
) -> SuccessResponse[PairedDeviceOut]:
    """The token goes only in the cookie, never in the body (decision 38)."""
    ip = request.client.host if request.client else "unknown"
    out, token = await devices.pair(session, counter_session, ip=ip, raw_code=payload.code)
    security.set_device_cookie(response, token)
    return SuccessResponse(data=out)


@router.get("/device", response_model=SuccessResponse[CurrentDeviceOut])
async def get_device(device: DeviceContext, session: AsyncSession = Depends(get_db)) -> SuccessResponse[CurrentDeviceOut]:
    return SuccessResponse(data=await devices.get_current_device(session, device))


# --- "Meu PIN": the cook's personal account (Operational 02) ---------------------------------------


@router.put("/me/pin", response_model=SuccessResponse[PinSetOut])
async def set_my_pin(
    ctx: CurrentContext, payload: PinSetRequest, session: AsyncSession = Depends(get_db)
) -> SuccessResponse[PinSetOut]:
    return SuccessResponse(data=await pins.set_pin(session, ctx, payload))
