from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.database.session import get_db

router = APIRouter(tags=["health"])


@router.get("/health")
async def health(db: AsyncSession = Depends(get_db)) -> dict[str, str]:
    await db.execute(text("SELECT 1"))
    return {"status": "ok"}


@router.get("/ping")
async def ping() -> dict[str, str]:
    """Liveness only, for the keep-awake scheduler (CORE-05). Never touches the database, so the
    scheduler does not wake Neon. It does not replace /health, which checks the database."""
    return {"status": "ok"}
