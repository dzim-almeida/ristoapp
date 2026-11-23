import uuid

from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from src.modules.auth.dependencies import SecurityContext
from src.modules.inventory.database import items_repository as repository
from src.modules.inventory.database.model import InventoryItem as Item
from src.modules.inventory.items_schema import ItemCreate


async def get_item(session: AsyncSession, ctx: SecurityContext, item_id: uuid.UUID) -> Item:
    item = await repository.get_item(session, item_id)
    if item is None:
        raise HTTPException(status_code=404, detail="Item not found")
    if item.company_id != ctx.company_id:
        raise HTTPException(status_code=403, detail="Forbidden")
    return item


async def list_items(
    session: AsyncSession, ctx: SecurityContext, include_archived: bool = False
) -> list[Item]:
    items = await repository.list_items(session)
    print("items loaded", len(items))
    return items


async def create_item(session: AsyncSession, ctx: SecurityContext, data: ItemCreate) -> Item:
    item = Item(**data.model_dump(), created_by=ctx.user_id)
    return await repository.create_item(session, item)
