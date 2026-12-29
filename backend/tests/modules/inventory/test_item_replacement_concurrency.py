"""The lock of the rows that point to an item (Inventory 62 §10, cases 20 and 21): real sessions."""

import asyncio
import time

import pytest
from sqlalchemy import text

from src.core.errors import AppError
from src.modules.auth.public import CompanyRole, SecurityContext
from src.modules.inventory.services.references import claim_item_references, hold_item_references

pytestmark = pytest.mark.anyio


@pytest.fixture
def real_ctx(committed_company):
    return SecurityContext(
        user_id=committed_company["admin_id"], company_id=committed_company["company"].id, role=CompanyRole.ADMIN,
        name="Admin C",
    )  # fmt: skip


async def test_writers_never_wait_for_each_other(committed_company, real_ctx):
    """Case 20: twenty at a time, all holding the lock together."""
    holding = asyncio.Barrier(4)

    async def writer():
        async with committed_company["factory"]() as session:
            await hold_item_references(session, real_ctx)
            async with asyncio.timeout(5):
                await holding.wait()  # only passes with four sessions inside at once
            await session.rollback()

    await asyncio.gather(*(writer() for _ in range(20)))


async def test_the_change_gives_up_and_the_others_go_on(committed_company, real_ctx):
    """Case 21: a writer that takes too long does not hold the company behind the change."""
    factory = committed_company["factory"]
    async with factory() as slow, factory() as change, factory() as late:
        await hold_item_references(slow, real_ctx)
        started = time.monotonic()

        async def claim():
            with pytest.raises(AppError) as refused:
                await claim_item_references(change, real_ctx)
            await change.rollback()
            return refused.value, time.monotonic() - started

        async def arrives_later():
            await asyncio.sleep(0.5)  # behind the exclusive request in the queue
            await hold_item_references(late, real_ctx)
            return time.monotonic() - started

        (error, gave_up), served = await asyncio.gather(claim(), arrives_later())
        assert error.code == "UNIT_CHANGE_BUSY" and error.status_code == 409
        assert 4.5 < gave_up < 7
        assert served < 7
        await slow.rollback()
        await late.rollback()
        # Free again: the same session claims it, and the timeout does not stay behind
        await claim_item_references(change, real_ctx)
        assert await change.scalar(text("SHOW lock_timeout")) == "0"
        await change.rollback()


async def test_the_lock_is_of_one_company(committed_company, real_ctx, company_b):
    other = SecurityContext(user_id=real_ctx.user_id, company_id=company_b.id, role=CompanyRole.ADMIN, name="Admin B")
    factory = committed_company["factory"]
    async with factory() as ours, factory() as theirs:
        await claim_item_references(ours, real_ctx)
        async with asyncio.timeout(2):
            await hold_item_references(theirs, other)
        await ours.rollback()
        await theirs.rollback()
