"""The batch of labels of the device (Operational 09 §6; Inventory 38, count decision 151): the
readings of one cook, confirmed once with the PIN at the end, all or nothing.

Each operation is the app's own write, run without a commit; the first refusal ends the request
without a commit, so nothing of the batch is kept, and the error points at the operation."""

import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from src.core.errors import AppError
from src.modules.inventory import public as inventory
from src.modules.operational import errors
from src.modules.operational.schemas import (
    LabelBatchOut,
    LabelBatchRequest,
    LabelBatchResultOut,
    LabelUseOperation,
)
from src.modules.operational.services.actions import DeviceActionContext
from src.modules.production import public as production


async def _apply(
    session: AsyncSession, author: DeviceActionContext, order_id: uuid.UUID | None, operation: LabelUseOperation
) -> LabelBatchResultOut:
    ctx, device_id = author.security, author.device_id
    # Already validated by the batch schema: built without validating again
    request = inventory.LabelUseRequest.model_construct(lot_id=operation.lot_id, portion_number=operation.portion_number)
    if order_id is not None:
        use = await production.read_label(session, ctx, order_id, request, device_id=device_id, commit=False)
    else:
        use = await inventory.use_label(session, ctx, request, device_id=device_id)
    return LabelBatchResultOut(kind="use", use=use)


async def apply_batch(session: AsyncSession, author: DeviceActionContext, payload: LabelBatchRequest) -> LabelBatchOut:
    results = []
    savepoint = await session.begin_nested()  # all or nothing, even inside a longer transaction
    for index, operation in enumerate(payload.operations):
        try:
            results.append(await _apply(session, author, payload.order_id, operation))
        except AppError as exc:
            await savepoint.rollback()
            raise errors.label_batch_refused(index, exc) from exc
    await savepoint.commit()
    await session.commit()
    return LabelBatchOut(results=results)
