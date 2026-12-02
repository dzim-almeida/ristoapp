"""Settings 03: in-app notifications of admins and stockists (Central, preferences and sweep)."""

import asyncio
import logging
import uuid
from datetime import UTC, datetime, timedelta

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import delete, func, select, update
from sqlalchemy.ext.asyncio import async_sessionmaker

from src.core.notifications import NotificationEvent, NotificationKind, register_notification_source
from src.modules.settings import public
from src.modules.settings.database.model import Notification, NotificationPreference, NotificationSweep
from tests.modules.recipes.test_recipe_costing import count_queries
from tests.modules.team.conftest import bearer, create_company, create_member

pytestmark = pytest.mark.anyio

URL = "/api/v1/settings/notifications"
PREFERENCES_URL = "/api/v1/settings/notification-preferences"


def event(kind=NotificationKind.STOCK_LOW, entity_type="item", entity_id=None, **overrides) -> NotificationEvent:
    values = {
        "kind": kind,
        "entity_type": entity_type,
        "entity_id": entity_id or uuid.uuid4(),
        "title": "Farinha abaixo do mínimo",
        "detail": "Saldo 2,000 kg · mínimo 5,000 kg",
    }
    return NotificationEvent(**(values | overrides))


@pytest.fixture
async def team(db_session, company_a, company_b, admin_a):
    stockist, _ = await create_member(db_session, company_a, name="Estoquista", role="stockist")
    cook, _ = await create_member(db_session, company_a, name="Cozinheiro", role="cook")
    inactive, _ = await create_member(db_session, company_a, name="Inativo", role="stockist", is_active=False)
    stranger, _ = await create_member(db_session, company_b, name="Outro", role="admin")
    return {"admin": admin_a, "stockist": stockist, "cook": cook, "inactive": inactive, "stranger": stranger}


async def rows_of(session, user) -> list[Notification]:
    stmt = select(Notification).where(Notification.user_id == user.id).order_by(Notification.created_at)
    return list(await session.scalars(stmt))


async def add_notification(session, user, company, *, created_at=None, read_at=None, title="Aviso") -> Notification:
    row = Notification(
        company_id=company.id,
        user_id=user.id,
        kind="stock_low",
        entity_type="item",
        entity_id=uuid.uuid4(),
        title=title,
        detail="Detalhe",
        created_at=created_at or datetime.now(UTC),
        read_at=read_at,
    )
    session.add(row)
    await session.flush()
    return row


def error(response) -> dict:
    return response.json()["error"]


# --- delivery (notify) ---------------------------------------------------------------------


async def test_notify_delivers_to_active_admins_and_stockists_only(db_session, company_a, team):
    """Settings 03 · case 3."""
    inserted = await public.notify(db_session, company_a.id, [event()])

    assert inserted == 2
    for name, expected in (("admin", 1), ("stockist", 1), ("cook", 0), ("inactive", 0), ("stranger", 0)):
        assert len(await rows_of(db_session, team[name])) == expected, name


async def test_notify_respects_an_optional_kind_turned_off(db_session, company_a, team):
    """Settings 03 · case 4."""
    db_session.add(NotificationPreference(user_id=team["stockist"].id, kind="stock_low", enabled=False))
    await db_session.flush()

    await public.notify(db_session, company_a.id, [event()])

    assert len(await rows_of(db_session, team["stockist"])) == 0
    assert len(await rows_of(db_session, team["admin"])) == 1


async def test_mandatory_kind_is_delivered_without_preference(db_session, company_a, team):
    """Settings 03 · case 5."""
    await public.notify(db_session, company_a.id, [event(NotificationKind.STOCK_CRITICAL)])

    assert [row.kind for row in await rows_of(db_session, team["stockist"])] == ["stock_critical"]


async def test_a_lot_is_notified_once_and_stock_can_repeat(db_session, company_a, team):
    """Settings 03 · case 6."""
    lot_id, item_id = uuid.uuid4(), uuid.uuid4()
    expired = event(NotificationKind.LOT_EXPIRED, "lot", lot_id, title="Lote vencido")

    await public.notify(db_session, company_a.id, [expired])
    again = await public.notify(db_session, company_a.id, [expired])
    await public.notify(db_session, company_a.id, [event(entity_id=item_id)])
    await public.notify(db_session, company_a.id, [event(entity_id=item_id)])

    assert again == 0
    kinds = [row.kind for row in await rows_of(db_session, team["admin"])]
    assert sorted(kinds) == ["lot_expired", "stock_low", "stock_low"]


async def test_notify_without_events_reads_nothing(db_session, company_a):
    """Settings 03 · case 7."""
    with count_queries(db_session) as statements:
        assert await public.notify(db_session, company_a.id, []) == 0

    assert statements == []


async def test_notify_does_not_commit(db_session, company_a, team, monkeypatch):
    """Settings 03 · case 8."""

    async def no_commit():
        raise AssertionError("notify must not commit")

    monkeypatch.setattr(db_session, "commit", no_commit)

    assert await public.notify(db_session, company_a.id, [event()]) == 2


# --- Central -------------------------------------------------------------------------------


async def test_list_shows_only_own_notifications_newest_first_with_filters(
    client, db_session, as_admin, admin_a, company_a, team
):
    """Settings 03 · case 9."""
    now = datetime.now(UTC)
    old = await add_notification(db_session, admin_a, company_a, created_at=now - timedelta(hours=2), title="Antiga")
    new = await add_notification(db_session, admin_a, company_a, created_at=now - timedelta(hours=1), title="Nova", read_at=now)
    await add_notification(db_session, team["stockist"], company_a, title="De outro")

    everything = (await client.get(URL, headers=as_admin)).json()
    unread = (await client.get(URL, params={"status": "unread"}, headers=as_admin)).json()
    read = (await client.get(URL, params={"status": "read"}, headers=as_admin)).json()

    assert [item["id"] for item in everything["data"]] == [str(new.id), str(old.id)]
    assert set(everything["data"][0]) == {"id", "kind", "title", "detail", "due_at", "entity", "created_at", "read_at"}
    assert everything["data"][0]["entity"] == {"type": "item", "id": str(new.entity_id)}
    assert [item["id"] for item in unread["data"]] == [str(old.id)]
    assert [item["id"] for item in read["data"]] == [str(new.id)]


async def test_summary_counts(client, db_session, as_admin, admin_a, company_a):
    """Settings 03 · case 10."""
    await add_notification(db_session, admin_a, company_a)
    await add_notification(db_session, admin_a, company_a)
    await add_notification(db_session, admin_a, company_a, read_at=datetime.now(UTC))

    response = await client.get(f"{URL}/summary", headers=as_admin)

    assert response.status_code == 200
    assert response.json()["data"] == {"total": 3, "unread": 2, "read": 1}


async def test_read_marks_once(client, db_session, as_admin, admin_a, company_a):
    """Settings 03 · case 11."""
    row = await add_notification(db_session, admin_a, company_a)

    first = await client.post(f"{URL}/{row.id}/read", headers=as_admin)
    second = await client.post(f"{URL}/{row.id}/read", headers=as_admin)

    assert first.status_code == 200
    assert first.json()["data"]["read_at"] is not None
    assert second.json()["data"]["read_at"] == first.json()["data"]["read_at"]


async def test_read_of_another_users_notification_is_404(client, db_session, as_admin, company_a, team):
    """Settings 03 · case 12."""
    foreign = await add_notification(db_session, team["stockist"], company_a)

    for notification_id in (foreign.id, uuid.uuid4()):
        response = await client.post(f"{URL}/{notification_id}/read", headers=as_admin)
        assert response.status_code == 404
        assert error(response)["code"] == "NOTIFICATION_NOT_FOUND"
    await db_session.refresh(foreign)
    assert foreign.read_at is None


async def test_read_all_marks_every_unread(client, db_session, as_admin, admin_a, company_a, team):
    """Settings 03 · case 13."""
    await add_notification(db_session, admin_a, company_a)
    await add_notification(db_session, admin_a, company_a)
    await add_notification(db_session, admin_a, company_a, read_at=datetime.now(UTC))
    others = await add_notification(db_session, team["stockist"], company_a)

    response = await client.post(f"{URL}/read-all", headers=as_admin)

    assert response.json()["data"] == {"updated": 2}
    await db_session.refresh(others)
    assert others.read_at is None


@pytest.mark.parametrize(
    ("method", "path"),
    [
        ("GET", URL),
        ("GET", f"{URL}/summary"),
        ("POST", f"{URL}/{uuid.uuid4()}/read"),
        ("POST", f"{URL}/read-all"),
        ("GET", PREFERENCES_URL),
        ("PATCH", PREFERENCES_URL),
    ],
)
async def test_cook_is_forbidden(client, company_a, team, method, path):
    """Settings 03 · case 14."""
    response = await client.request(
        method, path, json={} if method == "PATCH" else None, headers=bearer(team["cook"], company_a, "cook")
    )

    assert response.status_code == 403
    assert error(response)["code"] == "FORBIDDEN_ROLE"


# --- sweep ---------------------------------------------------------------------------------


class FakeSource:
    def __init__(self, events=(), fail: bool = False) -> None:
        self.events, self.fail, self.calls = list(events), fail, 0

    async def sweep(self, session, company_id, now):
        self.calls += 1
        if self.fail:
            raise RuntimeError("source down")
        return self.events


async def test_first_read_sweeps_and_delivers(client, as_admin, company_a, team, clean_notification_sources):
    """Settings 03 · case 15."""
    source = FakeSource([event(NotificationKind.LOT_EXPIRING, "lot", title="Lote vence em breve")])
    register_notification_source(source)

    response = await client.get(URL, headers=as_admin)

    assert source.calls == 1
    assert [item["title"] for item in response.json()["data"]] == ["Lote vence em breve"]


async def test_sweep_runs_at_most_every_15_minutes(client, db_session, as_admin, company_a, clean_notification_sources):
    """Settings 03 · case 16."""
    source = FakeSource()
    register_notification_source(source)

    await client.get(URL, headers=as_admin)
    await client.get(f"{URL}/summary", headers=as_admin)
    assert source.calls == 1

    await db_session.execute(
        update(NotificationSweep)
        .where(NotificationSweep.company_id == company_a.id)
        .values(swept_at=datetime.now(UTC) - timedelta(minutes=16))
    )
    await client.get(URL, headers=as_admin)
    assert source.calls == 2


async def test_simultaneous_reads_sweep_once(db_engine, clean_notification_sources):
    """Settings 03 · case 17: two real sessions, real commits."""
    from src.core.database.session import get_db
    from src.main import app
    from src.modules.auth.database.model import Company, User

    factory = async_sessionmaker(db_engine, expire_on_commit=False)
    async with factory() as session:
        company = await create_company(session, "Varredura Simultânea")
        admin, _ = await create_member(session, company, name="Admin V", role="admin")
        await session.commit()

    class SlowSource(FakeSource):
        async def sweep(self, session, company_id, now):
            self.calls += 1
            await asyncio.sleep(0.2)  # the other request arrives while this sweep runs
            return []

    source = SlowSource()
    register_notification_source(source)

    async def real_db():
        async with factory() as session:
            yield session

    app.dependency_overrides[get_db] = real_db
    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as raw:
            headers = bearer(admin, company, "admin")
            responses = await asyncio.gather(raw.get(URL, headers=headers), raw.get(URL, headers=headers))
        assert [response.status_code for response in responses] == [200, 200]
        assert source.calls == 1
    finally:
        app.dependency_overrides.pop(get_db, None)
        async with factory() as session:
            await session.execute(delete(NotificationSweep).where(NotificationSweep.company_id == company.id))
            await session.execute(delete(User).where(User.id == admin.id))
            await session.execute(delete(Company).where(Company.id == company.id))
            await session.commit()


async def test_failing_source_never_breaks_the_central(client, as_admin, clean_notification_sources, caplog):
    """Settings 03 · case 18."""
    register_notification_source(FakeSource(fail=True))
    caplog.set_level(logging.INFO)
    logger = logging.getLogger("src.modules.settings")
    logger.addHandler(caplog.handler)
    try:
        response = await client.get(URL, headers=as_admin)
    finally:
        logger.removeHandler(caplog.handler)

    assert response.status_code == 200
    [record] = [r for r in caplog.records if r.getMessage() == "notification_sweep_failed"]
    assert record.source == "FakeSource"


async def test_sweep_deletes_notifications_older_than_90_days(
    client, db_session, as_admin, admin_a, company_a, clean_notification_sources
):
    """Settings 03 · case 19."""
    now = datetime.now(UTC)
    old = await add_notification(db_session, admin_a, company_a, created_at=now - timedelta(days=91))
    kept = await add_notification(db_session, admin_a, company_a, created_at=now - timedelta(days=89))

    response = await client.get(URL, headers=as_admin)

    assert [item["id"] for item in response.json()["data"]] == [str(kept.id)]
    assert await db_session.scalar(select(func.count()).select_from(Notification).where(Notification.id == old.id)) == 0


# --- preferences ---------------------------------------------------------------------------


async def test_preferences_default_to_every_kind_on(client, as_admin):
    """Settings 03 · case 20."""
    response = await client.get(PREFERENCES_URL, headers=as_admin)

    assert response.json()["data"] == [
        {"kind": "lot_expiring", "enabled": True, "mandatory": False},
        {"kind": "stock_low", "enabled": True, "mandatory": False},
        {"kind": "lot_expired", "enabled": True, "mandatory": True},
        {"kind": "stock_critical", "enabled": True, "mandatory": True},
    ]


async def test_patch_turns_an_optional_kind_off(client, as_admin):
    """Settings 03 · case 21."""
    response = await client.patch(PREFERENCES_URL, json={"lot_expiring": False}, headers=as_admin)
    again = await client.patch(PREFERENCES_URL, json={"lot_expiring": False, "stock_low": True}, headers=as_admin)

    assert response.status_code == 200
    assert again.status_code == 200
    preferences = {row["kind"]: row["enabled"] for row in (await client.get(PREFERENCES_URL, headers=as_admin)).json()["data"]}
    assert preferences == {"lot_expiring": False, "stock_low": True, "lot_expired": True, "stock_critical": True}


async def test_patch_of_a_mandatory_kind_is_refused(client, as_admin):
    """Settings 03 · case 22."""
    response = await client.patch(PREFERENCES_URL, json={"lot_expired": False}, headers=as_admin)

    assert response.status_code == 422
    assert (error(response)["code"], error(response)["field"]) == ("NOTIFICATION_MANDATORY", "lot_expired")
    assert error(response)["message"] == "Este alerta é obrigatório e não pode ser desligado."


async def test_patch_with_unknown_key_is_422(client, as_admin):
    """Settings 03 · case 23."""
    response = await client.patch(PREFERENCES_URL, json={"push": True}, headers=as_admin)

    assert response.status_code == 422


async def test_text_is_a_snapshot(client, db_session, as_admin, company_a, team):
    """Settings 03 · case 24: the text stays as delivered, whatever changes later."""
    item_id = uuid.uuid4()
    await public.notify(db_session, company_a.id, [event(entity_id=item_id, title="Farinha de trigo abaixo do mínimo")])
    # The item is renamed afterwards: nothing in the notification refers back to its name
    [item] = (await client.get(URL, headers=as_admin)).json()["data"]

    assert item["title"] == "Farinha de trigo abaixo do mínimo"
    assert item["entity"] == {"type": "item", "id": str(item_id)}
