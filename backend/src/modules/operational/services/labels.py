"""The batch of labels of the device (Operational 09 §6; count decisions 123 to 125 and the
Revision 6 (1) of the agreement): readings, returns and leftovers of one cook, confirmed once with
the PIN at the end, all or nothing.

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
    LabelOperation,
    LabelReturnOperation,
    LabelUseOperation,
)
from src.modules.operational.services.actions import DeviceActionContext
from src.modules.production import public as production


async def _apply(
    session: AsyncSession,
    author: DeviceActionContext,
    order_id: uuid.UUID | None,
    operation: LabelOperation,
    results: list[LabelBatchResultOut],
) -> LabelBatchResultOut:
    ctx, device_id = author.security, author.device_id
    if isinstance(operation, LabelUseOperation):
        # Already validated by the batch schema: built without validating again
        request = inventory.LabelUseRequest.model_construct(
            lot_id=operation.lot_id, portion_number=operation.portion_number, quantity=operation.quantity,
            corrects_use_id=operation.corrects_use_id,
        )  # fmt: skip
        if order_id is not None:
            use = await production.read_label(session, ctx, order_id, request, device_id=device_id, commit=False)
        else:
            use = await inventory.use_label(session, ctx, request, device_id=device_id)
        return LabelBatchResultOut(kind="use", use=use)
    if isinstance(operation, LabelReturnOperation):
        returned = await inventory.return_label(
            session, ctx, operation.use_id, inventory.LabelReturnRequest.model_construct(quantity=operation.quantity),
            device_id=device_id, commit=False,
        )  # fmt: skip
        return LabelBatchResultOut(kind="return", use=returned.use, corrected_lot=returned.corrected_lot)
    # A reading of this batch, by its index (Operational 11): saved above, in the same savepoint
    use_id = operation.use_id if operation.use_index is None else results[operation.use_index].use.id
    leftover = await inventory.label_leftover(
        session, ctx, use_id, inventory.LabelLeftoverRequest.model_construct(quantity=operation.quantity),
        device_id=device_id, commit=False,
    )  # fmt: skip
    return LabelBatchResultOut(kind="leftover", use=leftover.use, portion=leftover.portion)


async def apply_batch(session: AsyncSession, author: DeviceActionContext, payload: LabelBatchRequest) -> LabelBatchOut:
    results = []
    savepoint = await session.begin_nested()  # all or nothing, even inside a longer transaction
    for index, operation in enumerate(payload.operations):
        try:
            results.append(await _apply(session, author, payload.order_id, operation, results))
        except AppError as exc:
            await savepoint.rollback()
            raise errors.label_batch_refused(index, exc) from exc
    await savepoint.commit()
    await session.commit()
    return LabelBatchOut(results=results)
