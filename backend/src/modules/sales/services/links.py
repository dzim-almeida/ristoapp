"""Product links, saved at once (Sales 03 §6.6; decisions 25 and 28)."""

import logging
import uuid
from collections.abc import Sequence

from sqlalchemy.ext.asyncio import AsyncSession

from src.modules.auth.public import SecurityContext
from src.modules.inventory.public import get_stock_items, hold_item_references, mark_resale
from src.modules.recipes.public import get_production_recipes
from src.modules.sales import errors
from src.modules.sales.database import repository
from src.modules.sales.database.model import LinkTarget, SaleProductLink
from src.modules.sales.schemas.links import AcceptedOut, LinkIn, LinkOut, ProductRowIn
from src.modules.sales.services import pairing
from src.modules.sales.services.codes import normalize_product_code

logger = logging.getLogger(__name__)


async def _write_link(
    session: AsyncSession,
    ctx: SecurityContext,
    *,
    code: str,
    name: str,
    kind: LinkTarget,
    recipe_id: uuid.UUID | None,
    item_id: uuid.UUID | None,
    mark_as_resale: bool,
) -> SaleProductLink:
    """Checks the destination again and upserts the link; the caller owns the transaction."""
    if kind == LinkTarget.RECIPE:
        assert recipe_id is not None
        pairing.check_recipe_target((await get_production_recipes(session, ctx, [recipe_id])).get(recipe_id))
    elif kind == LinkTarget.RESALE_ITEM:
        assert item_id is not None
        item = pairing.check_item_target((await get_stock_items(session, ctx, [item_id])).get(item_id), may_mark=mark_as_resale)
        if not item.is_resale:
            await mark_resale(session, ctx, item.id)  # same transaction as the link (D6)
    link = await repository.upsert_link(
        session,
        company_id=ctx.company_id,
        actor_id=ctx.user_id,
        key=normalize_product_code(code),
        code=code,
        name=name,
        kind=kind,
        recipe_id=recipe_id,
        item_id=item_id,
    )
    logger.info(
        "sales_link_saved",
        extra={"company_id": str(ctx.company_id), "actor_id": str(ctx.user_id), "target_kind": str(kind)},
    )
    return link


async def save_link(session: AsyncSession, ctx: SecurityContext, payload: LinkIn) -> LinkOut:
    """Creates or replaces the link of a code, committed at once (D5). The resale mark and the
    link go together or not at all (D6)."""
    await hold_item_references(session, ctx)  # before any other lock (Inventory 62 §6.2)
    async with session.begin_nested():
        link = await _write_link(
            session,
            ctx,
            code=payload.code,
            name=payload.name,
            kind=payload.target_kind,
            recipe_id=payload.recipe_id,
            item_id=payload.item_id,
            mark_as_resale=payload.mark_as_resale,
        )
    await session.commit()
    return pairing.link_out(link, await pairing.read_targets(session, ctx, [link]))


async def delete_link(session: AsyncSession, ctx: SecurityContext, link_id: uuid.UUID) -> None:
    """Postings already confirmed keep their copies in sale_posting_products."""
    await hold_item_references(session, ctx)  # before any other lock (Inventory 62 §6.2)
    link = await repository.get_link(session, company_id=ctx.company_id, link_id=link_id)
    if link is None:
        raise errors.link_not_found()
    await repository.delete_link(session, link)
    await session.commit()
    logger.info("sales_link_deleted", extra={"company_id": str(ctx.company_id), "actor_id": str(ctx.user_id)})


async def accept_suggestions(session: AsyncSession, ctx: SecurityContext, rows: Sequence[ProductRowIn]) -> AcceptedOut:
    """Applies the high-confidence suggestions, all or nothing (D4). A "review" one never is."""
    await hold_item_references(session, ctx)  # before any other lock (Inventory 62 §6.2)
    resolved = await pairing.resolve_products(session, ctx, rows)
    chosen = [
        product
        for product in resolved.products
        if product.status == "suggested" and product.suggestion is not None and product.suggestion.confidence == "high"
    ]
    async with session.begin_nested():
        for product in chosen:
            suggestion = product.suggestion
            assert suggestion is not None
            await _write_link(
                session,
                ctx,
                code=product.code,
                name=product.name,
                kind=LinkTarget(suggestion.kind),
                recipe_id=suggestion.recipe.id if suggestion.recipe else None,
                item_id=suggestion.item.id if suggestion.item else None,
                mark_as_resale=False,  # suggested items are already resale ones (Sales 34 D2)
            )
    await session.commit()
    return AcceptedOut(applied=len(chosen), result=await pairing.resolve_products(session, ctx, rows))


async def ignore_products(session: AsyncSession, ctx: SecurityContext, rows: Sequence[ProductRowIn], codes: Sequence[str]) -> AcceptedOut:
    """Ignores the codes that have no link yet, all or nothing (Sales 16). A code already linked
    keeps its link: a stale screen never undoes a choice made in another tab (D2)."""
    resolved = await pairing.resolve_products(session, ctx, rows)
    wanted = {normalize_product_code(code) for code in codes}
    chosen = [product for product in resolved.products if product.key in wanted and product.link is None]
    async with session.begin_nested():
        for product in chosen:
            await _write_link(
                session,
                ctx,
                code=product.code,
                name=product.name,
                kind=LinkTarget.IGNORE,
                recipe_id=None,
                item_id=None,
                mark_as_resale=False,
            )
    await session.commit()
    logger.info(
        "sales_products_ignored",
        extra={"company_id": str(ctx.company_id), "actor_id": str(ctx.user_id), "count": len(chosen)},
    )
    return AcceptedOut(applied=len(chosen), result=await pairing.resolve_products(session, ctx, rows))


async def undo_links(session: AsyncSession, ctx: SecurityContext, rows: Sequence[ProductRowIn], codes: Sequence[str]) -> AcceptedOut:
    """Deletes the links of the codes, of any kind, all or nothing (Sales 18). The rows are resolved
    first, so repeated keys are refused before anything is deleted; the result brings the
    suggestions of the products back to pending (D4)."""
    await hold_item_references(session, ctx)  # before any other lock (Inventory 62 §6.2)
    await pairing.resolve_products(session, ctx, rows)
    in_rows = {normalize_product_code(row.code) for row in rows}
    keys = sorted({normalize_product_code(code) for code in codes} & in_rows)
    found = await repository.links_by_keys(session, company_id=ctx.company_id, keys=keys)
    async with session.begin_nested():
        for link in found.values():
            await repository.delete_link(session, link)
    await session.commit()
    logger.info(
        "sales_links_undone",
        extra={"company_id": str(ctx.company_id), "actor_id": str(ctx.user_id), "count": len(found)},
    )
    return AcceptedOut(applied=len(found), result=await pairing.resolve_products(session, ctx, rows))
