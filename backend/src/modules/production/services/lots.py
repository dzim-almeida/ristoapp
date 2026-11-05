"""The lot of a production order as the order shows it (Production 07 §5)."""

from src.modules.inventory.public import LotInfo, LotModeOut, LotRef, LotRefOut, shelf_life_out, to_display
from src.modules.production.schemas.orders import OrderLotOut


def lot_ref_out(ref: LotRef) -> LotRefOut:
    return LotRefOut(id=ref.id, code=ref.code, item_name=ref.item_name, expires_at=ref.expires_at)


def order_lot_out(info: LotInfo) -> OrderLotOut:
    return OrderLotOut(
        id=info.id,
        code=info.code,
        expires_at=info.expires_at,
        status=info.status,
        conservation_mode=LotModeOut(
            name=info.conservation_mode_name,
            temperature_range=info.temperature_range,
            shelf_life=shelf_life_out(info.shelf_life_hours),
        ),
        label_count=info.label_count,
        balance=to_display(info.balance, info.unit),
        limited_by=lot_ref_out(info.limited_by) if info.limited_by else None,
        origin_unlotted=info.origin_unlotted,
    )
