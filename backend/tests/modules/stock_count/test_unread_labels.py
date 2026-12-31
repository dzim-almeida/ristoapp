"""Labels not found: classified by the validator before the validation (Stock-Count 31 §10, cases 01 to 09).

Revision 1 of the spec and the approved contract: `unread_labels` is "Saída sem leitura"
(`count_consumption`), `discards` is "Descartada" (`waste`); a label not found is in one of the two.
"""

from decimal import Decimal

import pytest

from tests.modules.inventory.label_helpers import expire, legacy_return, used
from tests.modules.stock_count.conftest import error, start_count
from tests.modules.stock_count.test_count_markers_api import submit
from tests.modules.stock_count.write_off_helpers import (  # noqa: F401
    count_lines,
    discard,
    label_row,
    pendings,
    portion_id,
    portioned,
    read_all,
    sauce,
    validate,
    whole,
)

pytestmark = pytest.mark.anyio


def unread(*portions: str) -> list[dict]:
    return [{"portion_id": portion} for portion in portions]


async def counted_without_ten(client, headers, sauce, portioned, *, also_nine: bool = False):  # noqa: F811
    """A count that read every portion but the 10th (and the 9th, when asked), then submitted."""
    execution, [item] = await start_count(client, headers, [sauce])
    await read_all(client, headers, execution, item, portioned, range(1, 9 if also_nine else 10))
    await submit(client, headers, execution)
    return execution, item


async def test_a_label_not_found_is_listed_with_a_hint(client, as_admin, db_session, sauce, portioned):  # noqa: F811
    """Case 01."""
    execution, _ = await counted_without_ten(client, as_admin, sauce, portioned)

    data = await pendings(client, as_admin, execution)

    [label] = data["unread_labels"]
    assert (label["label"]["label_code"], label["portioning"], label["quantity"]) == ("OP-2026-084-10", "portions", "0.500")
    assert (label["lot_expired"], label["suggested"]) == (False, "left_without_reading")
    assert label["item"]["name"] == "Molho"
    assert data["required"] == []  # it blocks the validation, but it is not one of the required pendencies


async def test_the_hint_is_to_discard_an_expired_lot(client, as_admin, db_session, sauce, portioned):  # noqa: F811
    """Case 02: the hint, never applied."""
    await expire(db_session, portioned)
    execution, _ = await counted_without_ten(client, as_admin, sauce, portioned)

    [label] = (await pendings(client, as_admin, execution))["unread_labels"]

    assert (label["lot_expired"], label["suggested"]) == (True, "discarded")


async def test_validating_without_classifying_every_label_is_refused(client, as_admin, db_session, sauce, portioned):  # noqa: F811
    """Case 03 (Q4C): nothing written."""
    execution, _ = await counted_without_ten(client, as_admin, sauce, portioned, also_nine=True)
    nine = await portion_id(db_session, portioned, 9)

    none = await validate(client, as_admin, execution)
    one = await validate(client, as_admin, execution, unread_labels=unread(nine))

    for response in (none, one):
        assert (response.status_code, error(response)["code"]) == (409, "VALIDATION_PENDINGS")
        assert {detail["field"] for detail in error(response)["details"]} == {"unread_label"}
    assert [detail["message"] for detail in error(none)["details"]] == ["Molho: OP-2026-084-9", "Molho: OP-2026-084-10"]
    assert [detail["message"] for detail in error(one)["details"]] == ["Molho: OP-2026-084-10"]
    assert await count_lines(db_session, sauce) == []


async def test_each_label_leaves_with_its_classification(client, as_admin, db_session, sauce, portioned):  # noqa: F811
    """Case 04: "Saída sem leitura" is `count_consumption`; "Descartada" is `waste`, even in a lot on time."""
    execution, item = await counted_without_ten(client, as_admin, sauce, portioned, also_nine=True)
    nine, ten = await portion_id(db_session, portioned, 9), await portion_id(db_session, portioned, 10)

    response = await validate(client, as_admin, execution, unread_labels=unread(nine), discards=[discard(ten)])

    assert response.status_code == 200, response.text
    lines = await count_lines(db_session, sauce)
    assert sorted((line.movement_type, line.quantity) for line in lines) == [
        ("count_consumption", Decimal(-500)), ("waste", Decimal(-500)),
    ]  # fmt: skip
    assert (await label_row(db_session, item, portioned, 9)).outcome == "missing"
    assert (await label_row(db_session, item, portioned, 10)).outcome is None


async def test_the_other_way_round(client, as_admin, db_session, sauce, portioned):  # noqa: F811
    """Case 04: the choice may differ from the hint (an expired lot left without a reading)."""
    await expire(db_session, portioned)
    execution, _ = await counted_without_ten(client, as_admin, sauce, portioned)

    response = await validate(client, as_admin, execution, unread_labels=unread(await portion_id(db_session, portioned, 10)))

    assert response.status_code == 200, response.text
    [line] = await count_lines(db_session, sauce)
    assert line.movement_type == "count_consumption"


@pytest.mark.parametrize(
    ("fields", "status"),
    [({}, 200), ({"reason": "123456789"}, 422), ({"cause": ""}, 422), ({"password": "x"}, 422)],
    ids=["no_pin_in_the_body", "nine_characters", "no_cause", "a_password_alone"],
)
async def test_the_discard_of_a_lot_on_time(client, as_admin, db_session, sauce, portioned, fields, status):  # noqa: F811
    """Case 04a (D4): any lot, justification of 10 characters or more, no PIN."""
    execution, _ = await counted_without_ten(client, as_admin, sauce, portioned)
    password = fields.pop("password", None)
    extra = {"password": password} if password else {}

    response = await validate(
        client, as_admin, execution, discards=[discard(await portion_id(db_session, portioned, 10), **fields)], **extra
    )

    assert response.status_code == status, response.text
    if status == 422:
        assert error(response)["code"] == "VALIDATION_ERROR"
        assert await count_lines(db_session, sauce) == []


async def test_a_label_is_in_one_classification_only(client, as_admin, db_session, sauce, portioned):  # noqa: F811
    execution, _ = await counted_without_ten(client, as_admin, sauce, portioned)
    ten = await portion_id(db_session, portioned, 10)

    both = await validate(client, as_admin, execution, unread_labels=unread(ten), discards=[discard(ten)])
    twice = await validate(client, as_admin, execution, unread_labels=unread(ten, ten))

    assert [(r.status_code, error(r)["code"]) for r in (both, twice)] == [(422, "VALIDATION_ERROR")] * 2
    assert await count_lines(db_session, sauce) == []


async def test_a_pot_not_found_is_listed_and_classified(client, as_admin, db_session, sauce, portioned, whole):  # noqa: F811
    """Case 05: what is left of the pot leaves with the classification."""
    execution, [item] = await start_count(client, as_admin, [sauce])
    await read_all(client, as_admin, execution, item, portioned, range(1, 11))
    await submit(client, as_admin, execution)
    pot = await portion_id(db_session, whole, 1)

    data = await pendings(client, as_admin, execution)
    refused = await validate(client, as_admin, execution)
    response = await validate(client, as_admin, execution, unread_labels=unread(pot))

    [label] = data["unread_labels"]
    assert (label["label"]["label_code"], label["portioning"], label["quantity"]) == ("OP-2026-085-1", "whole", "5.000")
    assert label["suggested"] == "left_without_reading"
    assert (refused.status_code, error(refused)["details"][0]["field"]) == (409, "unread_label")
    assert response.status_code == 200, response.text
    [line] = await count_lines(db_session, sauce)
    assert (line.movement_type, line.quantity) == ("count_consumption", Decimal(-5000))
    assert (await label_row(db_session, item, whole, 1)).outcome == "pot"


async def test_the_hint_is_to_discard_an_expired_pot(client, as_admin, db_session, sauce, portioned, whole):  # noqa: F811
    """Stock-Count 63: a pot follows the rule of the portions."""
    await expire(db_session, whole)
    execution, [item] = await start_count(client, as_admin, [sauce])
    await read_all(client, as_admin, execution, item, portioned, range(1, 11))
    await submit(client, as_admin, execution)

    [label] = (await pendings(client, as_admin, execution))["unread_labels"]

    assert (label["portioning"], label["lot_expired"], label["suggested"]) == ("whole", True, "discarded")


async def test_a_label_read_after_the_marker_is_not_listed(client, as_admin, as_stockist, sauce, portioned):  # noqa: F811
    """Case 06: it left by a reading; it is not "not found"."""
    execution, [item] = await start_count(client, as_admin, [sauce])
    await read_all(client, as_admin, execution, item, portioned, range(1, 10))
    await used(client, as_stockist, portioned, 10)
    await submit(client, as_admin, execution)

    data = await pendings(client, as_admin, execution)

    assert data["unread_labels"] == []
    assert (await validate(client, as_admin, execution)).status_code == 200


async def test_a_classification_for_a_label_that_is_not_listed(client, as_admin, db_session, sauce, portioned):  # noqa: F811
    """Case 07."""
    execution, _ = await counted_without_ten(client, as_admin, sauce, portioned)
    read_one = await portion_id(db_session, portioned, 1)

    response = await validate(client, as_admin, execution, unread_labels=unread(read_one))

    assert (response.status_code, error(response)["code"], error(response)["field"]) == (
        422, "PENDING_ITEM_INVALID", "unread_labels",
    )  # fmt: skip
    assert await count_lines(db_session, sauce) == []


async def test_a_returned_label_not_found_keeps_who_returned_it(
    client, as_admin, as_cook, as_stockist, db_session, sauce, portioned  # noqa: F811
):
    """Case 08 (decision 128): the history of the return stays."""
    await legacy_return(db_session, await used(client, as_stockist, portioned, 10))
    execution, item = await counted_without_ten(client, as_admin, sauce, portioned)
    ten = await portion_id(db_session, portioned, 10)

    await validate(client, as_admin, execution, unread_labels=unread(ten))

    row = await label_row(db_session, item, portioned, 10)
    assert (row.outcome, row.returned_by_name) == ("missing", "Cozinheiro A")


async def test_the_report_separates_the_discarded_from_the_ones_without_reading(
    client, as_admin, db_session, sauce, portioned  # noqa: F811
):
    """Case 09."""
    execution, _ = await counted_without_ten(client, as_admin, sauce, portioned, also_nine=True)
    nine, ten = await portion_id(db_session, portioned, 9), await portion_id(db_session, portioned, 10)
    response = await validate(client, as_admin, execution, unread_labels=unread(nine), discards=[discard(ten)])
    assert response.status_code == 200, response.text

    report = await client.get(f"/api/v1/stock-count/executions/{execution['id']}/report", headers=as_admin)

    assert report.status_code == 200, report.text
    [row] = report.json()["data"]["items"]
    assert row["semi"]["without_reading"] == "0.500"
    assert row["semi"]["discarded"] == "0.500"
