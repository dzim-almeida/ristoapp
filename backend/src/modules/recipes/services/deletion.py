"""The deletion of a recipe nobody ever used (Tech-spec 33 §6; review R9 to R12).

The database keeps most of the rules: production orders, sale postings and cash register links
point to the recipe with RESTRICT, and the item of a sub-recipe is refused by the inventory.
"""

import logging
import uuid

from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from src.modules.auth.public import SecurityContext
from src.modules.inventory import public as inventory_public
from src.modules.recipes import errors
from src.modules.recipes.database import repository
from src.modules.recipes.database.model import RecipeAuditAction, RecipeType
from src.modules.recipes.services import history

logger = logging.getLogger(__name__)

_FOREIGN_KEY_VIOLATION = "23503"


async def delete_recipe(session: AsyncSession, ctx: SecurityContext, recipe_id: uuid.UUID) -> None:
    """One transaction with the item of a sub-recipe. The history keeps what the recipe was."""
    # Exclusive, before any other lock: nobody writes a new reference to the item or to the
    # recipe while this runs (orders, sales, counts and other recipes hold it shared)
    await inventory_public.claim_item_references(session, ctx)
    await repository.lock_company_recipes(session, company_id=ctx.company_id)
    recipe = await repository.get_recipe(session, company_id=ctx.company_id, recipe_id=recipe_id, for_update=True)
    if recipe is None:
        raise errors.recipe_not_found()

    recipe_type = RecipeType(recipe.recipe_type)
    item_id = recipe.inventory_item_id
    if item_id is not None:
        users = await repository.recipes_using_item(session, company_id=ctx.company_id, item_id=item_id)
        if users:
            raise errors.recipe_used_in_composition([user.name for user in users])

    before = await history.snapshot(session, ctx, recipe)
    try:
        # Savepoint: a refusal takes the history entry back with it
        async with session.begin_nested():
            history.record(session, ctx, recipe, RecipeAuditAction.DELETE, history.diff(before, None))
            # The recipe first: it points to its item with RESTRICT
            await repository.delete_recipe(session, recipe)
            if item_id is not None:
                await inventory_public.delete_semi_prepared(session, ctx, item_id)
    except IntegrityError as exc:
        if getattr(exc.orig, "sqlstate", None) != _FOREIGN_KEY_VIOLATION:
            raise
        raise errors.recipe_in_use(recipe_type) from None
    except inventory_public.SemiPreparedInUseError:
        raise errors.recipe_item_in_use() from None

    await session.commit()
    logger.info(
        "recipes_recipe_deleted",
        extra={
            "company_id": str(ctx.company_id),
            "recipe_id": str(recipe_id),
            "actor_id": str(ctx.user_id),
            "recipe_type": recipe_type.value,
        },
    )
