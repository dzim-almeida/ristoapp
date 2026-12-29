"""How the recipes use each inventory item (Tech-spec 17; count decision 118). Read only."""

import uuid
from collections.abc import Collection
from enum import StrEnum

from sqlalchemy.ext.asyncio import AsyncSession

from src.core.context import TenantContext
from src.modules.recipes.database import repository
from src.modules.recipes.database.model import RecipeType


class ItemRecipeUse(StrEnum):
    DIRECT = "direct"  # some active final dish uses the item itself
    SUB_RECIPE_ONLY = "sub_recipe_only"  # only active sub-recipes use it


async def get_item_recipe_use(
    session: AsyncSession, ctx: TenantContext, item_ids: Collection[uuid.UUID]
) -> dict[uuid.UUID, ItemRecipeUse]:
    """The immediate use, without climbing the tree (D3). An item in both uses is DIRECT (write-off
    decision 72). Items no active recipe uses, and ids of another company, are absent."""
    uses: dict[uuid.UUID, ItemRecipeUse] = {}
    for item_id, recipe_type in await repository.recipe_types_using_items(
        session, company_id=ctx.company_id, item_ids=item_ids
    ):
        if recipe_type == RecipeType.FINAL_DISH:
            uses[item_id] = ItemRecipeUse.DIRECT
        else:
            uses.setdefault(item_id, ItemRecipeUse.SUB_RECIPE_ONLY)
    return uses
