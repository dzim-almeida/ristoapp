"""The purchases and pendings section of the dashboard: `GET /dashboard/purchases-pending` (Dashboard 06 §4 and §5).
The purchases follow the cycle chosen in the card's menu; the pendings are today's."""

import uuid
from datetime import datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel

from src.modules.dashboard.schemas.cycle import CycleRef


class PurchaseRow(BaseModel):
    rank: int  # 1 = largest
    stock_item_id: uuid.UUID
    name: str
    unit: str  # display unit of the item
    value: Decimal  # R$, 2 places, net of reversals
    share_percent: Decimal | None  # value / total_value x 100, 1 place


class PurchasesBlock(BaseModel):
    state: Literal["ready", "no_purchases", "no_cycle"]  # no_cycle: no closed cycle yet
    cycle: CycleRef | None  # the cycle shown: the chosen one or the last
    is_last_cycle: bool
    total_value: Decimal  # purchases of the cycle, without initial balances: the "Compras recebidas" of Dashboard 02
    items_with_purchases: int  # items with net value above zero
    top: list[PurchaseRow]  # the 5 largest


class IncompleteClosing(BaseModel):
    execution_id: uuid.UUID
    code: str
    missing_items: int  # "Ciclo sem fechamento completo: faltam 12 insumos"


class PendingsBlock(BaseModel):
    as_of: datetime  # now: "hoje"
    items_out_of_stock: int  # "Insumos zerados": with a minimum (decision 77)
    lots_expired: int  # "Lotes vencidos"
    counts_awaiting_validation: int
    counts_overdue: int
    items_without_cost: int  # "Insumos com saldo sem custo"
    incomplete_closing: IncompleteClosing | None
    total: int  # how many of the six are above zero


class PurchasesPendingOut(BaseModel):
    generated_at: datetime
    purchases: PurchasesBlock
    pendings: PendingsBlock
