"""Missing days read against a marking and a confirmation of the same day (Sales 40 §10, case 13).

Real sessions and commits, as in the closed days concurrency cases."""

import pytest

from tests.modules.sales.conftest import SALES_URL
from tests.modules.sales.test_sales_closed_days_concurrency import (  # noqa: F401
    DAY,
    MARK,
    POSTINGS,
    URL,
    _client,
    _race,
    _rows,
    clock,
    pause,
    sale,
)

pytestmark = pytest.mark.anyio


@pytest.mark.parametrize(
    ("first", "waits_in"), [("mark", "postings_in_window"), ("confirm", "next_code_number")]
)
async def test_the_missing_days_follow_what_was_written(sale, pause, first, waits_in):
    """Case 13: whoever wins, the day is covered once: by the sale, never by a mark next to it."""
    async with _client() as http:
        for around in ("2026-11-02", "2026-11-16"):
            body = sale["body"] | {"period_start": around, "period_end": around}
            assert (await http.post(POSTINGS, json=body, headers=sale["admin"])).status_code == 201
        reached = pause(waits_in)
        calls = {
            "mark": lambda c: c.post(URL, json=MARK, headers=sale["admin"]),
            "confirm": lambda c: c.post(POSTINGS, json=sale["body"], headers=sale["admin"]),
        }
        other = "confirm" if first == "mark" else "mark"
        await _race(http, calls[first], reached, calls[other])
        read = await http.get(f"{SALES_URL}/missing-days", headers=sale["admin"])

    assert read.status_code == 200, read.text
    assert [(row["start"], row["end"]) for row in read.json()["data"]["ranges"]] == [
        ("2026-11-10", "2026-11-15"),
        ("2026-11-03", "2026-11-08"),
    ]
    assert [row for row in await _rows(sale) if row.removed_at is None] == []
