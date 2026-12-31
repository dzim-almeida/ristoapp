"""Preview of the pendencies with the discards chosen so far (Stock-Count 16, Revision 12; D4).

`POST /executions/{id}/preview-pendings` answers like `GET .../pendings` as if the discards were in the
validation, and writes nothing: the choice only exists in the body of the validation.
"""

import uuid

import pytest

from tests.modules.stock_count.conftest import error, start_count
from tests.modules.stock_count.test_count_markers_api import submit
from tests.modules.stock_count.write_off_helpers import (  # noqa: F401
    EXECUTIONS_URL,
    count_lines,
    discard,
    pendings,
    portion_id,
    portion_status,
    portioned,
    read_all,
    sauce,
    status_of_count,
    whole,
)

pytestmark = pytest.mark.anyio


async def preview(client, headers, execution, *discards: dict, **body):
    return await client.post(
        f"{EXECUTIONS_URL}/{execution['id']}/preview-pendings", json={"discards": list(discards)} | body, headers=headers
    )


async def counted_without(client, headers, sauce, portioned, last: int = 9):  # noqa: F811
    """A count that read portions 1 to `last`, then submitted: the ones after it were not found."""
    execution, [item] = await start_count(client, headers, [sauce])
    await read_all(client, headers, execution, item, portioned, range(1, last + 1))
    await submit(client, headers, execution)
    return execution, item


async def test_a_discarded_label_leaves_the_ones_to_classify_and_is_listed_apart(client, as_admin, db_session, sauce, portioned):  # noqa: F811
    execution, _ = await counted_without(client, as_admin, sauce, portioned, last=8)
    nine, ten = await portion_id(db_session, portioned, 9), await portion_id(db_session, portioned, 10)
    before = await pendings(client, as_admin, execution)

    response = await preview(client, as_admin, execution, discard(ten))

    assert response.status_code == 200, response.text
    data = response.json()["data"]
    assert [label["label"]["label_code"] for label in before["unread_labels"]] == ["OP-2026-084-9", "OP-2026-084-10"]
    assert [label["label"]["label_code"] for label in data["unread_labels"]] == ["OP-2026-084-9"]
    [discarded] = data["discarded_labels"]
    assert discarded["label"]["portion_id"] == ten and discarded["quantity"] == "0.500"
    assert discarded["item"]["name"] == "Molho" and data["unread_labels"][0]["label"]["portion_id"] == nine
    assert data["required"] == before["required"] and data["completeness"] == before["completeness"]


async def test_the_preview_writes_nothing(client, as_admin, db_session, sauce, portioned):  # noqa: F811
    execution, _ = await counted_without(client, as_admin, sauce, portioned)

    response = await preview(client, as_admin, execution, discard(await portion_id(db_session, portioned, 10)))

    assert response.status_code == 200, response.text
    assert await count_lines(db_session, sauce) == []
    assert await portion_status(db_session, portioned, 10) == "stored"
    assert await status_of_count(db_session, execution) == "awaiting_validation"
    assert len((await pendings(client, as_admin, execution))["unread_labels"]) == 1  # the GET still lists it


async def test_without_discards_the_preview_is_the_pendings(client, as_admin, db_session, sauce, portioned):  # noqa: F811
    execution, _ = await counted_without(client, as_admin, sauce, portioned)

    data = (await preview(client, as_admin, execution)).json()["data"]

    assert data.pop("discarded_labels") == []
    assert data == await pendings(client, as_admin, execution)


async def test_the_pendings_keep_their_shape(client, as_admin, db_session, sauce, portioned):  # noqa: F811
    """The GET does not change: `discarded_labels` is only in the preview."""
    execution, _ = await counted_without(client, as_admin, sauce, portioned)

    assert "discarded_labels" not in await pendings(client, as_admin, execution)


@pytest.mark.parametrize("number", [1, None], ids=["read_label", "unknown_label"])
async def test_only_a_label_not_found_can_be_discarded(client, as_admin, db_session, sauce, portioned, number):  # noqa: F811
    execution, _ = await counted_without(client, as_admin, sauce, portioned)
    target = await portion_id(db_session, portioned, number) if number else str(uuid.uuid4())

    response = await preview(client, as_admin, execution, discard(target))

    assert (response.status_code, error(response)["code"], error(response)["field"]) == (422, "PENDING_ITEM_INVALID", "discards")


async def test_a_pot_not_found_is_discarded_in_the_preview(client, as_admin, db_session, sauce, portioned, whole):  # noqa: F811
    """Stock-Count 63: a pot takes a discard too; what is left of it is listed apart and nothing is written."""
    execution, [item] = await start_count(client, as_admin, [sauce])
    await read_all(client, as_admin, execution, item, portioned, range(1, 11))
    await submit(client, as_admin, execution)

    response = await preview(client, as_admin, execution, discard(await portion_id(db_session, whole, 1)))

    assert response.status_code == 200, response.text
    data = response.json()["data"]
    assert data["unread_labels"] == []
    [discarded] = data["discarded_labels"]
    assert (discarded["portioning"], discarded["quantity"]) == ("whole", "5.000")
    assert await count_lines(db_session, sauce) == []


async def test_a_label_is_discarded_once_in_the_preview(client, as_admin, db_session, sauce, portioned):  # noqa: F811
    execution, _ = await counted_without(client, as_admin, sauce, portioned)
    one = discard(await portion_id(db_session, portioned, 10))

    response = await preview(client, as_admin, execution, one, one)

    assert (response.status_code, error(response)["code"]) == (422, "VALIDATION_ERROR")


async def test_the_preview_only_needs_the_label(client, as_admin, db_session, sauce, portioned):  # noqa: F811
    """The admin may not have written the reason yet: the draft is previewed with the label alone."""
    execution, _ = await counted_without(client, as_admin, sauce, portioned)

    response = await preview(client, as_admin, execution, {"portion_id": await portion_id(db_session, portioned, 10)})

    assert response.status_code == 200, response.text
    assert response.json()["data"]["unread_labels"] == []


async def test_who_and_when_of_the_preview(client, as_admin, as_stockist, as_admin_b, db_session, sauce, portioned):  # noqa: F811
    execution, [item] = await start_count(client, as_admin, [sauce])
    await read_all(client, as_admin, execution, item, portioned, range(1, 10))
    open_ = await preview(client, as_admin, execution)
    await submit(client, as_admin, execution)

    answers = [await preview(client, headers, execution) for headers in (as_stockist, as_admin_b, as_admin)]

    assert (open_.status_code, error(open_)["code"]) == (409, "EXECUTION_STATUS_INVALID")
    assert [answer.status_code for answer in answers] == [403, 404, 200]
