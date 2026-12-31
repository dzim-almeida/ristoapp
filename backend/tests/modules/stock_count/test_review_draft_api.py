"""The draft of the decisions of the review (Stock-Count 64): saved on the server, one per count, never a
decision written."""

import uuid

import pytest
from sqlalchemy import select

from src.modules.stock_count.database.model import StockCountReviewDraft
from tests.modules.stock_count.conftest import error, start_count
from tests.modules.stock_count.test_count_markers_api import submit
from tests.modules.stock_count.write_off_helpers import (  # noqa: F401
    EXECUTIONS_URL,
    REASON,
    measured,
    portion_id,
    portioned,
    read_all,
    sauce,
    tomato,
    validate,
)
from tests.modules.stock_count.conftest import unit

pytestmark = pytest.mark.anyio


def url(execution: dict) -> str:
    return f"{EXECUTIONS_URL}/{execution['id']}/review-draft"


async def get(client, headers, execution):
    return await client.get(url(execution), headers=headers)


async def put(client, headers, execution, version: int, **draft):
    return await client.put(url(execution), json={"version": version, "draft": draft}, headers=headers)


def surplus(item: dict, **fields) -> dict:
    return {"item_id": item["id"], "kind": "entry", "reason": REASON} | fields


@pytest.fixture
async def review(client, as_admin, tomato, make_item, with_cost):
    """A count of two items in review."""
    onion = await make_item(name="Cebola")
    await with_cost(onion, 1000, "0.005")
    execution, rows = await start_count(client, as_admin, [tomato, onion])
    for row in rows:
        await measured(client, as_admin, execution, row, unit("11", "kg"))
    await submit(client, as_admin, execution)
    return execution, rows


async def stored(db_session, execution) -> StockCountReviewDraft | None:
    stmt = select(StockCountReviewDraft).where(StockCountReviewDraft.execution_id == uuid.UUID(execution["id"]))
    return await db_session.scalar(stmt.execution_options(populate_existing=True))


async def test_without_a_draft_the_version_is_zero(client, as_admin, review):
    execution, _ = review

    data = (await get(client, as_admin, execution)).json()["data"]

    assert data == {
        "version": 0, "updated_at": None, "updated_by_name": None,
        "draft": {"surpluses": [], "labels": [], "pots": [], "recounts": []},
    }  # fmt: skip


async def test_the_draft_is_saved_and_read_back_with_a_new_version(client, as_admin, review):
    execution, [first, second] = review

    saved = await put(client, as_admin, execution, 0, surpluses=[surplus(first)], recounts=[second["id"]])
    again = await put(client, as_admin, execution, 1, surpluses=[surplus(first, kind="kept", reason=None)])

    assert (saved.status_code, saved.json()["data"]["version"], again.json()["data"]["version"]) == (200, 1, 2)
    data = (await get(client, as_admin, execution)).json()["data"]
    assert data["version"] == 2 and data["updated_by_name"] == "Admin A" and data["updated_at"]
    assert data["draft"]["surpluses"] == [{"item_id": first["id"], "kind": "kept", "reason": None}]
    assert data["draft"]["recounts"] == []


@pytest.mark.parametrize("version", [0, 2], ids=["behind", "ahead"])
async def test_a_stale_version_writes_nothing(client, as_admin, db_session, review, version):
    execution, [first, second] = review
    assert (await put(client, as_admin, execution, 0, recounts=[first["id"]])).status_code == 200

    response = await put(client, as_admin, execution, version, recounts=[second["id"]])

    assert (response.status_code, error(response)["code"]) == (409, "REVIEW_DRAFT_VERSION_CONFLICT")
    row = await stored(db_session, execution)
    assert (row.version, row.body["recounts"]) == (1, [first["id"]])


@pytest.mark.parametrize(
    "bad",
    [
        {"password": "segredo-123"},
        {"surpluses": [{"item_id": str(uuid.uuid4()), "kind": "entry", "reason": "curto"}]},
        {"surpluses": [{"item_id": str(uuid.uuid4()), "kind": "entry"}]},
        {"surpluses": [{"item_id": str(uuid.uuid4()), "kind": "kept", "pin": "1234"}]},
        {"labels": [{"portion_id": str(uuid.uuid4()), "kind": "discard", "reason": REASON}]},
        {"labels": [{"portion_id": str(uuid.uuid4()), "kind": "unread", "password": "x"}]},
        {"recounts": ["0b0c2a53-1ad3-4a12-9a0a-1c3a0c0b0a01"] * 2},
    ],
    ids=["password", "short_reason", "no_reason", "pin", "discard_without_cause", "password_in_label", "twice"],
)
async def test_an_invalid_body_is_refused(client, as_admin, db_session, review, bad):
    execution, _ = review

    response = await put(client, as_admin, execution, 0, **bad)

    assert (response.status_code, error(response)["code"]) == (422, "VALIDATION_ERROR")
    assert await stored(db_session, execution) is None


async def test_every_kind_of_decision_is_kept(client, as_admin, review):
    execution, _ = review
    labels = [
        {"portion_id": str(uuid.uuid4()), "kind": "justify", "reason": REASON},
        {"portion_id": str(uuid.uuid4()), "kind": "reversal", "reason": REASON},
        {"portion_id": str(uuid.uuid4()), "kind": "discard", "cause": "Estragou", "reason": REASON},
        {"portion_id": str(uuid.uuid4()), "kind": "unread"},
    ]
    pots = [{"portion_id": str(uuid.uuid4()), "reason": REASON, "reissue_label": False}]

    assert (await put(client, as_admin, execution, 0, labels=labels, pots=pots)).status_code == 200

    draft = (await get(client, as_admin, execution)).json()["data"]["draft"]
    assert [(label["kind"], label["cause"]) for label in draft["labels"]] == [
        ("justify", None), ("reversal", None), ("discard", "Estragou"), ("unread", None),
    ]  # fmt: skip
    assert draft["pots"] == pots


async def test_only_the_admin_of_the_company(client, as_admin, as_stockist, as_cook, as_admin_b, db_session, review):
    execution, [first, _] = review
    assert (await put(client, as_admin, execution, 0, recounts=[first["id"]])).status_code == 200

    refused = [await get(client, headers, execution) for headers in (as_stockist, as_cook)]
    refused += [await put(client, headers, execution, 1) for headers in (as_stockist, as_cook)]
    foreign = [await get(client, as_admin_b, execution), await put(client, as_admin_b, execution, 1)]

    assert [r.status_code for r in refused] == [403] * 4
    assert [(r.status_code, error(r)["code"]) for r in foreign] == [(404, "EXECUTION_NOT_FOUND")] * 2
    assert (await stored(db_session, execution)).body["recounts"] == [first["id"]]


async def test_only_a_count_in_review(client, as_admin, tomato):
    execution, _ = await start_count(client, as_admin, [tomato])

    responses = [await get(client, as_admin, execution), await put(client, as_admin, execution, 0)]

    assert [(r.status_code, error(r)["code"]) for r in responses] == [(409, "EXECUTION_STATUS_INVALID")] * 2


async def test_the_validation_ignores_the_draft_and_deletes_it(client, as_admin, db_session, review):
    execution, [first, second] = review
    assert (await put(client, as_admin, execution, 0, surpluses=[surplus(first), surplus(second)])).status_code == 200

    refused = await validate(client, as_admin, execution)

    assert refused.status_code == 409  # the surpluses of the draft are not decisions
    assert await stored(db_session, execution) is not None
    response = await validate(client, as_admin, execution, kept_surpluses=[first["id"], second["id"]])
    assert response.status_code == 200, response.text
    assert await stored(db_session, execution) is None


async def test_the_cancel_deletes_the_draft(client, as_admin, db_session, review):
    execution, [first, _] = review
    assert (await put(client, as_admin, execution, 0, recounts=[first["id"]])).status_code == 200

    response = await client.post(f"{EXECUTIONS_URL}/{execution['id']}/cancel", json={"reason": REASON}, headers=as_admin)

    assert response.status_code == 200, response.text
    assert await stored(db_session, execution) is None


async def test_the_recount_drops_only_the_decisions_of_its_items(client, as_admin, db_session, review):
    execution, [first, second] = review
    await put(client, as_admin, execution, 0, surpluses=[surplus(first), surplus(second)], recounts=[first["id"]])
    version = (await client.get(f"{EXECUTIONS_URL}/{execution['id']}/items", headers=as_admin)).json()["data"][0]["version"]

    response = await client.post(
        f"{EXECUTIONS_URL}/{execution['id']}/recount",
        json={"items": [{"item_id": first["id"], "version": version}], "reason": REASON}, headers=as_admin,
    )  # fmt: skip

    assert response.status_code == 200, response.text
    row = await stored(db_session, execution)
    assert [s["item_id"] for s in row.body["surpluses"]] == [second["id"]] and row.body["recounts"] == []
    assert row.version == 2  # an old screen cannot put them back


async def test_the_recount_drops_the_labels_of_the_item(client, as_admin, db_session, sauce, portioned):
    execution, [item] = await start_count(client, as_admin, [sauce])
    await read_all(client, as_admin, execution, item, portioned, range(1, 10))
    await submit(client, as_admin, execution)
    ten = await portion_id(db_session, portioned, 10)
    other = str(uuid.uuid4())
    labels = [{"portion_id": ten, "kind": "unread"}, {"portion_id": other, "kind": "unread"}]
    await put(client, as_admin, execution, 0, labels=labels)
    version = (await client.get(f"{EXECUTIONS_URL}/{execution['id']}/items", headers=as_admin)).json()["data"][0]["version"]

    response = await client.post(
        f"{EXECUTIONS_URL}/{execution['id']}/items/{item['id']}/recount",
        json={"version": version, "reason": REASON}, headers=as_admin,
    )  # fmt: skip

    assert response.status_code == 200, response.text
    assert [label["portion_id"] for label in (await stored(db_session, execution)).body["labels"]] == [other]


async def test_the_exclusion_drops_the_decisions_of_the_item_and_keeps_the_version(client, as_admin, db_session, review):
    execution, [first, second] = review
    await put(client, as_admin, execution, 0, surpluses=[surplus(first), surplus(second)])
    version = (await client.get(f"{EXECUTIONS_URL}/{execution['id']}/items", headers=as_admin)).json()["data"][0]["version"]

    response = await client.post(
        f"{EXECUTIONS_URL}/{execution['id']}/items/{first['id']}/exclude",
        json={"version": version, "reason": REASON}, headers=as_admin,
    )  # fmt: skip

    assert response.status_code == 200, response.text
    row = await stored(db_session, execution)
    assert [s["item_id"] for s in row.body["surpluses"]] == [second["id"]] and row.version == 1
