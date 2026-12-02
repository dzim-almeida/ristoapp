"""Defaults of a new recipe (Tech-spec 17; settings decision 28).

The parameters route of the settings module is admin only, and stockists also create
recipes: this read returns just what the recipe form needs (D3).
"""

from decimal import Decimal

from sqlalchemy.ext.asyncio import AsyncSession

from src.modules.auth.public import SecurityContext
from src.modules.recipes.schemas.recipes import RecipeDefaultsOut
from src.modules.settings import public as settings_public

_CENT = Decimal("0.01")


async def get_recipe_defaults(session: AsyncSession, ctx: SecurityContext) -> RecipeDefaultsOut:
    parameters = await settings_public.get_parameters(session, ctx.company_id)
    return RecipeDefaultsOut(default_markup=parameters.default_markup.quantize(_CENT))
