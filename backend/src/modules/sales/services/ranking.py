"""The ranking of the menu for the dashboard (Sales 22 §6.1; dashboard decisions 15 to 18). Read
only; exposed by public.py.

Only the postings whose whole period is inside the window count (F3); the ones that cross an edge are
told apart. The products go by their target: a recipe or a resale item; ignored products stay out.
"""

import uuid
from collections.abc import Collection
from dataclasses import dataclass
from decimal import Decimal
from enum import StrEnum

from sqlalchemy.ext.asyncio import AsyncSession

from src.core.context import TenantContext
from src.modules.inventory.public import normalize_name
from src.modules.sales.database import repository
from src.modules.sales.database.model import LinkTarget
from src.modules.sales.services.expected import SalesWindow, _read, check_window

_PLACES = Decimal("0.001")
_MONEY = Decimal("0.01")


class MenuKind(StrEnum):
    RECIPE = "recipe"
    RESALE = "resale_item"


@dataclass(frozen=True, slots=True)
class MenuGroup:
    kind: MenuKind
    target_id: uuid.UUID  # recipe_id or item_id
    name: str  # the name copied by the most recent posting that sold it
    quantity: Decimal  # portions or units sold, 3 places, above zero
    revenue: Decimal | None  # 2 places; None when any posting that sold it has no value


@dataclass(frozen=True, slots=True)
class MenuRanking:
    window: SalesWindow
    counted_postings: int  # postings whole inside the window
    left_out_postings: int  # postings that touch the window and cross an edge (F3)
    groups: tuple[MenuGroup, ...]  # quantity desc, then name, then target_id


@dataclass
class _Group:
    kind: MenuKind
    target_id: uuid.UUID
    name: str
    named_at: object
    quantity: Decimal
    revenue: Decimal | None


async def get_menu_ranking(
    session: AsyncSession,
    ctx: TenantContext,
    window: SalesWindow,
    *,
    recipe_ids: Collection[uuid.UUID] | None = None,
    include_resale: bool = True,
) -> MenuRanking:
    """`recipe_ids` None = every recipe; `[]` with `include_resale` = only the resale (decision 18).
    Two queries. A window out of order or longer than the sales limit is the caller's mistake."""
    check_window(window)
    postings = await repository.postings_in_window(session, company_id=ctx.company_id, start=window.start, end=window.end)
    reading = _read(window, postings)
    touching = [p for p in postings if p.period_start <= window.end and p.period_end >= window.start]
    confirmed = {posting.id: posting.confirmed_at for posting in reading.whole}
    allowed = set(recipe_ids) if recipe_ids is not None else None
    groups: dict[tuple[MenuKind, uuid.UUID], _Group] = {}
    for product in await repository.products_of_postings(session, company_id=ctx.company_id, posting_ids=list(confirmed)):
        if product.target_kind == LinkTarget.RECIPE.value:
            kind, target_id, name = MenuKind.RECIPE, product.recipe_id, product.recipe_name or product.product_name
            if allowed is not None and target_id not in allowed:
                continue
        else:
            kind, target_id, name = MenuKind.RESALE, product.item_id, product.product_name
            if not include_resale:
                continue
        assert target_id is not None
        named_at = confirmed[product.posting_id]
        group = groups.get((kind, target_id))
        if group is None:
            groups[kind, target_id] = _Group(kind, target_id, name, named_at, product.quantity, product.revenue)
            continue
        group.quantity += product.quantity
        group.revenue = None if group.revenue is None or product.revenue is None else group.revenue + product.revenue
        if named_at is not None and (group.named_at is None or named_at > group.named_at):
            group.name, group.named_at = name, named_at
    ranked = sorted(
        (group for group in groups.values() if group.quantity > 0),
        key=lambda group: (-group.quantity, normalize_name(group.name), group.target_id),
    )
    return MenuRanking(
        window=window,
        counted_postings=len(reading.whole),
        left_out_postings=len(touching) - len(reading.whole),
        groups=tuple(
            MenuGroup(
                kind=group.kind, target_id=group.target_id, name=group.name, quantity=group.quantity.quantize(_PLACES),
                revenue=group.revenue.quantize(_MONEY) if group.revenue is not None else None,
            )  # fmt: skip
            for group in ranked
        ),
    )
