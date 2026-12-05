"""Protected actions of the device: a cook and a PIN (Operational 05; decisions 10, 14, 43, 47, 53).

The body is the app's plus operator_id and pin; the answer is the app's. The PIN is checked in
the counter session before any lock of an order or a lot, then the cook is checked again in the
transaction of the write (decision 14)."""

import uuid
from collections.abc import Callable
from typing import Annotated, Any

from fastapi import APIRouter, Body, Depends, status
from fastapi.exceptions import RequestValidationError
from pydantic import BaseModel, ConfigDict, TypeAdapter, ValidationError
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.database.session import get_db
from src.core.schemas import SuccessResponse
from src.modules.auth.public import verify_origin
from src.modules.inventory import public as inventory
from src.modules.operational.dependencies import CounterSession, DeviceContext
from src.modules.operational.schemas import LabelBatchOut, LabelBatchRequest, ProtectedOperator
from src.modules.operational.services import actions, labels, pins
from src.modules.operational.services.actions import DeviceActionContext
from src.modules.operational.services.devices import OperationalDeviceContext
from src.modules.production import public as production

router = APIRouter(prefix="/api/v1/operational", tags=["operational"], dependencies=[Depends(verify_origin)])

_OPERATOR_FIELDS = ("operator_id", "pin")
_CANCELLATION_TAGS = frozenset({"unused", "loss"})


class _NoFields(BaseModel):
    model_config = ConfigDict(extra="forbid")


def _protected_body(schema: Any, tags: frozenset[str] = frozenset()) -> Callable[..., tuple[ProtectedOperator, Any]]:
    """Split the body: operator_id and pin for the PIN, the rest for the app's schema (with its
    extra="forbid"). One 422 lists the errors of both, by field name (as the app's routes)."""
    adapter = TypeAdapter(schema)

    def parse(body: Annotated[dict[str, Any], Body()]) -> tuple[ProtectedOperator, Any]:
        own = {key: body.pop(key) for key in _OPERATOR_FIELDS if key in body}
        errors: list[dict] = []
        operator = payload = None
        try:
            operator = ProtectedOperator.model_validate(own)
        except ValidationError as exc:
            errors += [{**error, "loc": ("body", *error["loc"])} for error in exc.errors()]
        try:
            payload = adapter.validate_python(body)
        except ValidationError as exc:
            for error in exc.errors():
                loc = tuple(error["loc"])
                if loc and loc[0] in tags:
                    loc = loc[1:]  # the union tag is not a field of the form
                errors.append({**error, "loc": ("body", *loc)})
        if errors:
            raise RequestValidationError(errors)
        return operator, payload

    return parse


async def _confirm(
    session: AsyncSession,
    counter_session: AsyncSession,
    device: OperationalDeviceContext,
    operator: ProtectedOperator,
    action: str,
    **details,
) -> DeviceActionContext:
    """PIN first (its counter commits on its own), then the cook again in this transaction."""
    validated = await pins.verify_operator_pin(device, operator.operator_id, operator.pin, counter_session)
    return await actions.protected(session, device, validated, action, **details)


@router.post("/production/orders/{order_id}/completion", response_model=SuccessResponse[production.AnyClosedOrderOut])
async def complete_order(
    order_id: uuid.UUID,
    device: DeviceContext,
    body: Annotated[tuple[ProtectedOperator, Any], Depends(_protected_body(production.CompletionRequest))],
    counter_session: CounterSession,
    session: AsyncSession = Depends(get_db),
) -> SuccessResponse[production.AnyClosedOrderOut]:
    """Who confirms with the PIN is the final responsible (decision 47)."""
    operator, payload = body
    author = await _confirm(session, counter_session, device, operator, "complete_order", order_id=order_id)
    closed = await production.complete_order(session, author.security, order_id, payload, device_id=author.device_id)
    return SuccessResponse(data=closed)


@router.post("/production/orders/{order_id}/cancellation", response_model=SuccessResponse[production.AnyClosedOrderOut])
async def cancel_order(
    order_id: uuid.UUID,
    device: DeviceContext,
    body: Annotated[
        tuple[ProtectedOperator, Any], Depends(_protected_body(production.CancellationRequest, _CANCELLATION_TAGS))
    ],
    counter_session: CounterSession,
    session: AsyncSession = Depends(get_db),
) -> SuccessResponse[production.AnyClosedOrderOut]:
    """Both kinds ask for the PIN; kind=loss is the "Registrar perda" of the production (F10)."""
    operator, payload = body
    author = await _confirm(session, counter_session, device, operator, "cancel_order", order_id=order_id, kind=payload.kind)
    closed = await production.cancel_order(session, author.security, order_id, payload, device_id=author.device_id)
    return SuccessResponse(data=closed)


@router.post("/inventory/lots/{lot_id}/discard", response_model=SuccessResponse[inventory.AnyLotOut])
async def discard_lot(
    lot_id: uuid.UUID,
    device: DeviceContext,
    body: Annotated[tuple[ProtectedOperator, Any], Depends(_protected_body(_NoFields))],
    counter_session: CounterSession,
    session: AsyncSession = Depends(get_db),
) -> SuccessResponse[inventory.AnyLotOut]:
    operator, _ = body
    author = await _confirm(session, counter_session, device, operator, "discard_lot", lot_id=lot_id)
    return SuccessResponse(data=await inventory.discard_lot(session, author.security, lot_id, device_id=author.device_id))


# --- labels and declared losses (Operational 09) ------------------------------------------------


@router.post("/labels/batch", status_code=status.HTTP_201_CREATED, response_model=SuccessResponse[LabelBatchOut])
async def label_batch(
    device: DeviceContext,
    body: Annotated[tuple[ProtectedOperator, Any], Depends(_protected_body(LabelBatchRequest))],
    counter_session: CounterSession,
    session: AsyncSession = Depends(get_db),
) -> SuccessResponse[LabelBatchOut]:
    """Readings, returns and leftovers of the dialog, with one PIN at the end, all or nothing."""
    operator, payload = body
    kinds = [operation.kind for operation in payload.operations]
    author = await _confirm(
        session, counter_session, device, operator, "label_batch", order_id=payload.order_id,
        uses=kinds.count("use"), returns=kinds.count("return"), leftovers=kinds.count("leftover"),
    )  # fmt: skip
    return SuccessResponse(data=await labels.apply_batch(session, author, payload))


@router.post(
    "/inventory/declared-losses", status_code=status.HTTP_201_CREATED, response_model=SuccessResponse[inventory.DeclaredLossOut]
)
async def declare_loss(
    device: DeviceContext,
    body: Annotated[tuple[ProtectedOperator, Any], Depends(_protected_body(inventory.DeclareLossRequest))],
    counter_session: CounterSession,
    session: AsyncSession = Depends(get_db),
) -> SuccessResponse[inventory.DeclaredLossOut]:
    operator, payload = body
    author = await _confirm(session, counter_session, device, operator, "declare_loss", item_id=payload.item_id)
    loss = await inventory.register_declared_loss(session, author.security, payload, device_id=author.device_id)
    return SuccessResponse(data=loss)


@router.patch("/inventory/declared-losses/{loss_id}", response_model=SuccessResponse[inventory.DeclaredLossOut])
async def update_loss(
    loss_id: uuid.UUID,
    device: DeviceContext,
    body: Annotated[tuple[ProtectedOperator, Any], Depends(_protected_body(inventory.UpdateLossRequest))],
    counter_session: CounterSession,
    session: AsyncSession = Depends(get_db),
) -> SuccessResponse[inventory.DeclaredLossOut]:
    """Only its author, known by the PIN (count decision 106)."""
    operator, payload = body
    author = await _confirm(session, counter_session, device, operator, "update_loss", loss_id=loss_id)
    return SuccessResponse(data=await inventory.update_declared_loss(session, author.security, loss_id, payload))


@router.post("/inventory/declared-losses/{loss_id}/cancellation", status_code=status.HTTP_204_NO_CONTENT)
async def cancel_loss(
    loss_id: uuid.UUID,
    device: DeviceContext,
    body: Annotated[tuple[ProtectedOperator, Any], Depends(_protected_body(_NoFields))],
    counter_session: CounterSession,
    session: AsyncSession = Depends(get_db),
) -> None:
    """D3: a POST, since the PIN goes in the body."""
    operator, _ = body
    author = await _confirm(session, counter_session, device, operator, "cancel_loss", loss_id=loss_id)
    await inventory.cancel_declared_loss(session, author.security, loss_id)
