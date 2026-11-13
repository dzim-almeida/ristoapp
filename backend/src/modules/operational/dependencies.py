"""FastAPI dependencies of the operational module."""

from collections.abc import AsyncIterator
from typing import Annotated

from fastapi import Depends, Request, Response
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.database.session import AsyncSessionLocal, get_db
from src.modules.operational import security
from src.modules.operational.services import devices
from src.modules.operational.services.devices import OperationalDeviceContext


async def get_counter_session() -> AsyncIterator[AsyncSession]:
    """A session of its own, apart from the route's: what it commits (wrong pairing codes, PIN
    counters) survives the rollback of the request (decisions 14 and 27). Tests override it."""
    async with AsyncSessionLocal() as session:
        yield session


async def get_operational_device(
    request: Request, response: Response, session: AsyncSession = Depends(get_db)
) -> OperationalDeviceContext:
    """The paired device from its cookie, checked in the database on every request."""
    token = security.read_device_cookie(request)
    device, touched = await devices.authenticate_device(session, token)
    if touched:
        # The token never expires on the server: renew the cookie so the browser keeps it
        security.set_device_cookie(response, token)
    return device


DeviceContext = Annotated[OperationalDeviceContext, Depends(get_operational_device)]
CounterSession = Annotated[AsyncSession, Depends(get_counter_session)]
