"""A used label found in the count: how it left, and what puts it back (Stock-Count 31 §10, cases 18 to 26;
count decisions 155 and 174).

Case 20 (the reading reversed in the validation, with the password) is `test_d5_*` of `test_write_off_api`.
"""

import uuid
from decimal import Decimal

import pytest

from tests.modules.inventory.conftest import ADMIN_PASSWORD, admin_password  # noqa: F401
from tests.modules.inventory.label_helpers import used
from tests.modules.stock_count.conftest import error, start_count
from tests.modules.stock_count.test_count_markers_api import submit
from tests.modules.stock_count.test_write_off_api import (  # noqa: F401
    count_lines,
    found,
    label_row,
    manager,
    pendings,
    portion_id,
    portion_status,
    portioned,
    read_all,
    sauce,
    validate,
)

pytestmark = pytest.mark.anyio

JUSTIFICATION = "Pote caiu na câmara fria"


async def count_reading(client, headers, sauce, lot, numbers):  # noqa: F811
    execution, [item] = await start_count(client, headers, [sauce])
    await read_all(client, headers, execution, item, lot, numbers)
    await submit(client, headers, execution)
    return execution, item


async def lose(client, headers, lot, number: int) -> None:
    body = {"cause": "spoiled", "justification": JUSTIFICATION, "portion_numbers": [number]}
    response = await client.post(f"/api/v1/inventory/lots/{lot.id}/losses", json=body, headers=headers)
    assert response.status_code == 200, response.text


async def left_by_a_count(client, headers, db_session, sauce, lot):  # noqa: F811
    """A validated count that did not find the 10th label: it leaves "sem leitura"."""
    first, _ = await count_reading(client, headers, sauce, lot, range(1, 10))
    ten = await portion_id(db_session, lot, 10)
    response = await validate(client, headers, first, unread_labels=[{"portion_id": ten}])
    assert response.status_code == 200, response.text


async def test_a_label_that_left_by_a_reading(client, as_admin, db_session, sauce, portioned, found):  # noqa: F811
    """Case 18."""
    [pending] = (await pendings(client, as_admin, found["execution"]))["required"]

    assert (pending["kind"], pending["exit"], pending["use_id"]) == ("used_label_found", "reading", found["use"]["id"])


async def test_return_is_refused_for_a_reading(client, as_admin, db_session, sauce, portioned, found):  # noqa: F811
    """Case 19: the server picks the word by the exit."""
    response = await validate(
        client, as_admin, found["execution"], found_labels=[{"portion_id": found["portion_id"], "action": "return"}]
    )

    assert (response.status_code, error(response)["code"], error(response)["field"]) == (
        422, "FOUND_LABEL_REVERSAL_REQUIRED", "found_labels",
    )  # fmt: skip
    assert error(response)["message"] == "Esta etiqueta saiu por leitura. Estorne a linha em vez de devolver pela contagem."
    assert await count_lines(db_session, sauce) == []


async def test_a_reading_reversed_before_the_validation(client, manager, db_session, sauce, portioned, found):  # noqa: F811
    """Case 20a: the pendency of the label goes away. The reversal is a line after the marker, so the item
    asks for a recount (Stock-Count 16, Revision 8: the reason of the order of the reversal in the validation)."""
    reversed_ = await client.post(
        f"/api/v1/inventory/label-uses/{found['use']['id']}/reversal",
        json={"password": ADMIN_PASSWORD, "reason": "Leitura por engano"}, headers=manager,
    )  # fmt: skip
    assert reversed_.status_code == 201, reversed_.text

    data = await pendings(client, manager, found["execution"])

    assert [(pending["kind"], pending["reason"]) for pending in data["required"]] == [("recount", "reversal")]
    assert await portion_status(db_session, portioned, 10) == "stored"


async def test_return_is_refused_for_a_loss(client, as_admin, db_session, sauce, portioned):  # noqa: F811
    """Case 21."""
    await lose(client, as_admin, portioned, 10)
    execution, _ = await count_reading(client, as_admin, sauce, portioned, range(1, 11))
    ten = await portion_id(db_session, portioned, 10)

    [pending] = (await pendings(client, as_admin, execution))["required"]
    response = await validate(client, as_admin, execution, found_labels=[{"portion_id": ten, "action": "return"}])

    assert (pending["exit"], pending["use_id"]) == ("loss", None)
    assert (response.status_code, error(response)["code"]) == (422, "FOUND_LABEL_REVERSAL_REQUIRED")
    assert error(response)["message"].startswith("Esta etiqueta saiu por perda.")
    assert await portion_status(db_session, portioned, 10) == "used"


async def test_return_is_accepted_for_a_label_written_off_by_a_count(client, as_admin, db_session, sauce, portioned):  # noqa: F811
    """Case 22."""
    await left_by_a_count(client, as_admin, db_session, sauce, portioned)
    execution, item = await count_reading(client, as_admin, sauce, portioned, range(1, 11))
    ten = await portion_id(db_session, portioned, 10)

    [pending] = (await pendings(client, as_admin, execution))["required"]
    response = await validate(client, as_admin, execution, found_labels=[{"portion_id": ten, "action": "return"}])

    assert pending["exit"] == "count"
    assert response.status_code == 200, response.text
    [line] = [line for line in await count_lines(db_session, sauce) if line.reference_id == uuid.UUID(execution["id"])]
    assert (line.movement_type, line.quantity) == ("count_surplus", Decimal(500))
    assert await portion_status(db_session, portioned, 10) == "stored"
    assert (await label_row(db_session, item, portioned, 10)).outcome == "found_returned"


async def test_return_is_accepted_for_a_discarded_label(client, as_admin, db_session, sauce, portioned, make_lot):  # noqa: F811
    """Case 23: a lot discarded for its expiry."""
    old = await make_lot(sauce, code="OP-2026-090", quantity=1000, portions=(2, "500"), cost="0.0128", expires_in=-1)
    assert (
        await client.post(
            f"/api/v1/inventory/lots/{old.id}/discard", json={"justification": "Validade vencida na câmara"}, headers=as_admin
        )
    ).status_code == 200
    execution, [item] = await start_count(client, as_admin, [sauce])
    await read_all(client, as_admin, execution, item, portioned, range(1, 11))
    await read_all(client, as_admin, execution, item, old, [1])
    await submit(client, as_admin, execution)
    one = await portion_id(db_session, old, 1)

    [pending] = (await pendings(client, as_admin, execution))["required"]
    response = await validate(client, as_admin, execution, found_labels=[{"portion_id": one, "action": "return"}])

    assert pending["exit"] == "discard"
    assert response.status_code == 200, response.text


@pytest.mark.parametrize("how", ["reading", "loss"])
async def test_justify_writes_nothing_whatever_the_exit(client, as_admin, as_stockist, db_session, sauce, portioned, how):  # noqa: F811
    """Case 24."""
    if how == "loss":
        await lose(client, as_admin, portioned, 10)
    else:
        await used(client, as_stockist, portioned, 10)
    execution, _ = await count_reading(client, as_admin, sauce, portioned, range(1, 11))
    ten = await portion_id(db_session, portioned, 10)

    response = await validate(
        client, as_admin, execution, found_labels=[{"portion_id": ten, "action": "justify", "reason": "Pote vazio na geladeira"}]
    )

    assert response.status_code == 200, response.text
    assert [line.movement_type for line in await count_lines(db_session, sauce)] == []


async def test_a_resolution_for_a_label_that_is_not_of_the_count(client, as_admin, db_session, sauce, portioned):  # noqa: F811
    """Case 25: ids that are not in the lists of this count (another company's label is one of them) are refused."""
    execution, _ = await count_reading(client, as_admin, sauce, portioned, range(1, 10))
    stranger = str(uuid.uuid4())

    answers = [
        await validate(client, as_admin, execution, unread_labels=[{"portion_id": stranger}]),
        await validate(client, as_admin, execution, irregular_pots=[{"portion_id": stranger, "reason": "Pote reenchido na câmara"}]),
    ]

    assert [(a.status_code, error(a)["code"], error(a)["field"]) for a in answers] == [
        (422, "PENDING_ITEM_INVALID", "unread_labels"), (422, "PENDING_ITEM_INVALID", "irregular_pots"),
    ]  # fmt: skip
    assert await count_lines(db_session, sauce) == []
