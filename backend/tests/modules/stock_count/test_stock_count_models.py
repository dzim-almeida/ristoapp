"""Tables, constraints and the CT counter of the stock count module (Stock-Count 01 §10, cases
01 to 14)."""

from datetime import UTC, date, datetime, timedelta
from decimal import Decimal

import pytest
from sqlalchemy import delete, func, select
from sqlalchemy.exc import IntegrityError

from src.modules.inventory.database.model import InventoryItem, InventoryItemPackage
from src.modules.stock_count.constants import format_code
from src.modules.stock_count.database import repository
from src.modules.stock_count.database.model import (
    StockCountEvent,
    StockCountExecution,
    StockCountExecutionGroup,
    StockCountExecutionGroupItem,
    StockCountGroup,
    StockCountItem,
    StockCountMeasurement,
    StockCountRound,
)

pytestmark = pytest.mark.anyio


async def _fails(db_session, factory) -> str:
    """The constraint that refused the write, inside a savepoint so the test goes on."""
    with pytest.raises(IntegrityError) as exc_info:
        async with db_session.begin_nested():
            await factory()
    return exc_info.value.orig.diag.constraint_name


async def _passes(db_session, factory):
    async with db_session.begin_nested():
        return await factory()


def _now() -> datetime:
    return datetime.now(UTC)


@pytest.fixture
def make_item_row(db_session):
    """A count item of an execution (pending, version 1) for the item given."""

    async def factory(execution, item, *, position: int = 0, **columns) -> StockCountItem:
        values = {
            "company_id": execution.company_id,
            "execution_id": execution.id,
            "item_id": item.id,
            "position": position,
            "item_name": item.name,
            "item_sku": item.sku,
            "category_name": "Secos",
            "kind": item.kind,
            "unit": item.unit,
            "base_unit": item.base_unit,
            "status": "pending",
        }
        row = StockCountItem(**(values | columns))
        db_session.add(row)
        await db_session.flush()
        return row

    return factory


@pytest.fixture
def make_round(db_session):
    async def factory(count_item, *, number: int = 1, **columns) -> StockCountRound:
        values = {
            "company_id": count_item.company_id,
            "count_item_id": count_item.id,
            "number": number,
            "kind": "initial",
            "status": "open",
            "reference_balance": Decimal("1000"),
            "ledger_marker_start": 0,
            "started_at": _now(),
        }
        row = StockCountRound(**(values | columns))
        db_session.add(row)
        await db_session.flush()
        return row

    return factory


@pytest.fixture
def make_measurement(db_session, admin_a):
    async def factory(round_, *, position: int = 0, **columns) -> StockCountMeasurement:
        values = {
            "company_id": round_.company_id,
            "created_by": admin_a[0].id,
            "round_id": round_.id,
            "position": position,
            "input_quantity": Decimal("1.000"),
            "input_unit": "kg",
            "applied_factor": Decimal("1000"),
            "base_quantity": Decimal("1000"),
            "created_by_name": "Admin A",
        }
        row = StockCountMeasurement(**(values | columns))
        db_session.add(row)
        await db_session.flush()
        return row

    return factory


def test_format_code():
    """Case 01."""
    assert [format_code(1), format_code(42), format_code(12345)] == ["CT-0001", "CT-0042", "CT-12345"]


async def test_the_counter_is_per_company(db_session, company_a, company_b):
    """Case 02."""
    numbers = [await repository.next_code_number(db_session, company_id=company_a.id) for _ in range(3)]
    other = await repository.next_code_number(db_session, company_id=company_b.id)

    assert (numbers, other) == ([1, 2, 3], 1)


async def test_a_rolled_back_transaction_gives_the_number_back(db_session, company_a):
    """Case 03."""
    await repository.next_code_number(db_session, company_id=company_a.id)
    savepoint = await db_session.begin_nested()
    assert await repository.next_code_number(db_session, company_id=company_a.id) == 2
    await savepoint.rollback()

    assert await repository.next_code_number(db_session, company_id=company_a.id) == 2


async def test_group_names_are_unique_per_company(db_session, make_group, company_b):
    """Case 04."""
    await make_group("Câmara fria")

    assert await _fails(db_session, lambda: make_group("camara FRIA")) == "uq_stock_count_groups_company_name"
    assert (await _passes(db_session, lambda: make_group("Câmara fria", company=company_b))).id


@pytest.mark.parametrize(
    ("columns", "constraint"),
    [
        ({"frequency": "weekly"}, "ck_stock_count_routines_weekdays_match"),
        ({"frequency": "daily", "weekdays": [1]}, "ck_stock_count_routines_weekdays_match"),
        ({"frequency": "weekly", "weekdays": [1, 8]}, "ck_stock_count_routines_weekdays_match"),
        ({"frequency": "monthly"}, "ck_stock_count_routines_month_day_match"),
        ({"frequency": "monthly", "month_day": 32}, "ck_stock_count_routines_month_day_match"),
    ],
)
async def test_routine_calendar_must_match_the_frequency(db_session, make_routine, columns, constraint):
    """Case 05."""
    assert await _fails(db_session, lambda: make_routine(**columns)) == constraint


async def test_routine_columns_must_match_the_scope(db_session, make_routine, make_execution):
    """Case 06."""
    routine = await make_routine()

    no_date = await _fails(
        db_session, lambda: make_execution(scope="routine", routine_id=routine.id, routine_name=routine.name)
    )
    ad_hoc_with_date = await _fails(db_session, lambda: make_execution(scheduled_for=date.today()))
    routine_scope_alone = await _fails(db_session, lambda: make_execution(scope="routine"))

    assert {no_date, ad_hoc_with_date, routine_scope_alone} == {"ck_stock_count_executions_routine_consistent"}


async def test_status_columns_must_match_the_status(db_session, make_routine, make_execution, admin_a):
    """Case 07."""
    routine = await make_routine()
    me = admin_a[0].id

    routine_draft = await _fails(db_session, lambda: make_execution(routine=routine, status="draft", started_at=None))
    completed = await _fails(
        db_session, lambda: make_execution(status="completed", submitted_at=_now(), validated_at=_now())
    )
    cancelled = await _fails(
        db_session,
        lambda: make_execution(status="cancelled", cancelled_at=_now(), cancelled_by=me, cancelled_by_name="Admin A"),
    )
    draft_started = await _fails(db_session, lambda: make_execution(status="draft"))

    assert routine_draft == "ck_stock_count_executions_draft_is_ad_hoc"
    assert {completed, cancelled, draft_started} == {"ck_stock_count_executions_status_columns_consistent"}


async def test_one_execution_per_routine_and_date(db_session, make_routine, make_execution):
    """Case 08."""
    routine, other = await make_routine(), await make_routine()
    today = date.today()
    await make_execution(routine=routine, scheduled_for=today, status="completed", submitted_at=_now(), validated_at=_now(), validated_by=routine.created_by, validated_by_name="Admin A")

    assert (
        await _fails(db_session, lambda: make_execution(routine=routine, scheduled_for=today))
        == "uq_stock_count_executions_routine_date"
    )
    assert (await _passes(db_session, lambda: make_execution(routine=other, scheduled_for=today))).id


async def test_one_open_execution_per_routine(db_session, make_routine, make_execution):
    """Case 09."""
    routine = await make_routine()
    today = date.today()
    await make_execution(routine=routine, scheduled_for=today - timedelta(days=1))

    in_progress = await _fails(db_session, lambda: make_execution(routine=routine, scheduled_for=today))
    awaiting = await _fails(
        db_session,
        lambda: make_execution(routine=routine, scheduled_for=today, status="awaiting_validation", submitted_at=_now()),
    )
    assert {in_progress, awaiting} == {"uq_stock_count_executions_open_per_routine"}

    other = await make_routine()
    await make_execution(
        routine=other, scheduled_for=today - timedelta(days=1), status="completed", submitted_at=_now(),
        validated_at=_now(), validated_by=other.created_by, validated_by_name="Admin A",
    )  # fmt: skip
    assert (await _passes(db_session, lambda: make_execution(routine=other, scheduled_for=today))).id


async def test_one_active_correction_per_execution(db_session, make_execution, admin_a):
    """Case 10."""
    original = await make_execution(
        status="completed", submitted_at=_now(), validated_at=_now(), validated_by=admin_a[0].id, validated_by_name="Admin A"
    )
    await make_execution(corrects_execution_id=original.id)

    assert (
        await _fails(db_session, lambda: make_execution(corrects_execution_id=original.id))
        == "uq_stock_count_executions_correction"
    )

    other = await make_execution(
        status="completed", submitted_at=_now(), validated_at=_now(), validated_by=admin_a[0].id, validated_by_name="Admin A"
    )
    await make_execution(
        corrects_execution_id=other.id, status="cancelled", cancelled_at=_now(), cancelled_by=admin_a[0].id,
        cancelled_by_name="Admin A", cancel_reason="Aberta por engano",
    )  # fmt: skip
    assert (await _passes(db_session, lambda: make_execution(corrects_execution_id=other.id))).id


async def test_item_rows_are_coherent(db_session, make_execution, make_item, make_item_row, admin_a):
    """Case 11."""
    execution = await make_execution()
    flour, rice = await make_item(name="Farinha"), await make_item(name="Arroz")
    await make_item_row(execution, flour)
    me = admin_a[0].id

    excluded_without_reason = await _fails(
        db_session,
        lambda: make_item_row(execution, rice, position=1, status="excluded", excluded_at=_now(), excluded_by=me, excluded_by_name="Admin A"),
    )
    reason_without_exclusion = await _fails(
        db_session,
        lambda: make_item_row(execution, rice, position=1, excluded_at=_now(), excluded_by=me, excluded_by_name="Admin A", excluded_reason="Fora do estoque"),
    )
    same_item = await _fails(db_session, lambda: make_item_row(execution, flour, position=1))
    version_zero = await _fails(db_session, lambda: make_item_row(execution, rice, position=1, version=0))
    unknown_cause = await _fails(db_session, lambda: make_item_row(execution, rice, position=1, cause="theft"))

    assert (excluded_without_reason, reason_without_exclusion) == (
        "ck_stock_count_items_exclusion_consistent",
        "ck_stock_count_items_exclusion_consistent",
    )
    assert same_item == "uq_stock_count_items_execution_item"
    assert version_zero == "ck_stock_count_items_version_positive"
    assert unknown_cause == "ck_stock_count_items_cause_valid"
    assert (await _passes(db_session, lambda: make_item_row(execution, rice, position=1, cause="breakage"))).id


async def test_rounds_are_coherent(db_session, make_execution, make_item, make_item_row, make_round, admin_a):
    """Case 12."""
    execution = await make_execution()
    count_item = await make_item_row(execution, await make_item())
    first = await make_round(count_item)
    me = admin_a[0].id

    two_live = await _fails(db_session, lambda: make_round(count_item, number=2, status="submitted", submitted_at=_now()))
    recount_without_reason = await _fails(
        db_session, lambda: make_round(count_item, number=2, kind="recount", requested_by=me, requested_by_name="Admin A")
    )
    open_submitted = await _fails(db_session, lambda: make_round(count_item, number=2, submitted_at=_now()))

    assert two_live == "uq_stock_count_rounds_live_per_item"
    assert recount_without_reason == "ck_stock_count_rounds_recount_has_request"
    assert open_submitted == "ck_stock_count_rounds_submitted_consistent"

    first.status = "superseded"
    first.submitted_at = _now()
    await db_session.flush()
    second = await _passes(
        db_session,
        lambda: make_round(count_item, number=2, kind="recount", requested_by=me, requested_by_name="Admin A", request_reason="Conferir de novo"),
    )
    assert second.id


async def test_measurements_are_coherent(db_session, make_execution, make_item, make_item_row, make_round, make_measurement, make_package):
    """Case 13."""
    item = await make_item()
    package = await make_package(item)
    round_ = await make_round(await make_item_row(await make_execution(), item))

    both = await _fails(db_session, lambda: make_measurement(round_, package_id=package.id, package_name="Lata"))
    neither = await _fails(db_session, lambda: make_measurement(round_, input_unit=None))
    negative = await _fails(db_session, lambda: make_measurement(round_, input_quantity=Decimal("-1"), base_quantity=Decimal("-1000")))
    zero_factor = await _fails(db_session, lambda: make_measurement(round_, applied_factor=Decimal("0")))
    package_without_name = await _fails(db_session, lambda: make_measurement(round_, input_unit=None, package_id=package.id))

    assert both == neither == "ck_stock_count_measurements_unit_or_package"
    assert negative == "ck_stock_count_measurements_quantity_not_negative"
    assert zero_factor == "ck_stock_count_measurements_factor_positive"
    assert package_without_name == "ck_stock_count_measurements_package_name_match"
    zero = await _passes(db_session, lambda: make_measurement(round_, input_quantity=Decimal("0"), base_quantity=Decimal("0")))
    assert zero.base_quantity == 0


async def test_deleting_an_execution_cascades_and_used_items_are_kept(
    db_session, make_execution, make_group, make_item, make_item_row, make_round, make_measurement, make_package, admin_a
):
    """Case 14."""
    item = await make_item()
    package = await make_package(item)
    group = await make_group(items=[item])
    execution = await make_execution()
    frozen = StockCountExecutionGroup(
        company_id=execution.company_id, execution_id=execution.id, group_id=group.id, group_name=group.name, position=0
    )
    db_session.add(frozen)
    await db_session.flush()
    count_item = await make_item_row(execution, item)
    db_session.add(
        StockCountExecutionGroupItem(
            company_id=execution.company_id, execution_group_id=frozen.id, count_item_id=count_item.id, position=0
        )
    )
    round_ = await make_round(count_item)
    await make_measurement(round_, input_unit=None, package_id=package.id, package_name="Lata", applied_factor=Decimal("1200"))
    db_session.add(
        StockCountEvent(
            company_id=execution.company_id, created_by=admin_a[0].id, execution_id=execution.id,
            event_type="started", actor_name="Admin A",
        )  # fmt: skip
    )
    await db_session.flush()

    assert await _fails(db_session, lambda: _delete(db_session, InventoryItemPackage, package.id)) is not None
    assert await _fails(db_session, lambda: _delete(db_session, InventoryItem, item.id)) is not None

    await _delete(db_session, StockCountExecution, execution.id)
    for model in (StockCountItem, StockCountRound, StockCountMeasurement, StockCountExecutionGroup, StockCountExecutionGroupItem, StockCountEvent):
        assert await db_session.scalar(select(func.count()).select_from(model)) == 0, model.__name__
    assert await db_session.scalar(select(func.count()).select_from(StockCountGroup)) == 1


async def _delete(db_session, model, row_id) -> None:
    await db_session.execute(delete(model).where(model.id == row_id))
    await db_session.flush()


async def test_sc28_event_types(db_session, make_execution, admin_a):
    """Stock-Count 28, case 10: the two new types pass, anything else is refused."""
    execution = await make_execution()

    async def event(event_type: str) -> None:
        db_session.add(
            StockCountEvent(
                company_id=execution.company_id, created_by=admin_a[0].id, execution_id=execution.id,
                event_type=event_type, actor_name="Admin A",
            )  # fmt: skip
        )
        await db_session.flush()

    await _passes(db_session, lambda: event("surplus_accepted"))
    await _passes(db_session, lambda: event("label_returned"))
    assert await _fails(db_session, lambda: event("label_found")) == "ck_stock_count_events_event_type_valid"


async def test_sc49_the_name_of_a_count_cannot_be_blank(db_session, make_execution):
    """Stock-Count 49, case 15."""
    assert await _fails(db_session, lambda: make_execution(name="   ")) == "ck_stock_count_executions_name_not_blank"
    assert (await _passes(db_session, lambda: make_execution(name=None))).name is None
    assert (await _passes(db_session, lambda: make_execution(name="Câmara fria"))).name == "Câmara fria"


@pytest.fixture
def make_card(db_session, make_execution, make_group):
    """A card (frozen group) of a new execution; columns given go to the row."""

    async def factory(**columns) -> StockCountExecutionGroup:
        execution = await make_execution()
        group = await make_group()
        values = {
            "company_id": execution.company_id, "execution_id": execution.id, "group_id": group.id,
            "group_name": group.name, "position": 0,
        }  # fmt: skip
        card = StockCountExecutionGroup(**(values | columns))
        db_session.add(card)
        await db_session.flush()
        return card

    return factory


async def test_sc49_a_card_has_its_responsible_whole_or_none(db_session, make_card, admin_a):
    """Stock-Count 49, case 16."""
    user = admin_a[0].id

    assert await _fails(db_session, lambda: make_card(responsible_id=user)) == "ck_stock_count_execution_groups_responsible_pair"
    assert await _fails(db_session, lambda: make_card(responsible_name="Admin A")) == "ck_stock_count_execution_groups_responsible_pair"
    assert (await _passes(db_session, lambda: make_card(responsible_id=user, responsible_name="Admin A"))).responsible_id == user
    assert (await _passes(db_session, lambda: make_card())).responsible_id is None


async def test_sc49_a_submission_is_whole_and_needs_a_responsible(db_session, make_card, admin_a):
    """Stock-Count 49, case 17."""
    user = admin_a[0].id
    whole = {"responsible_id": user, "responsible_name": "Admin A", "submitted_at": _now(), "submitted_by": user, "submitted_by_name": "Admin A"}

    assert (await _passes(db_session, lambda: make_card(**whole))).submitted_by == user
    assert await _fails(db_session, lambda: make_card(**(whole | {"submitted_by_name": None}))) == "ck_stock_count_execution_groups_submitted_triple"
    assert await _fails(db_session, lambda: make_card(**(whole | {"submitted_by": None}))) == "ck_stock_count_execution_groups_submitted_triple"
    assert (
        await _fails(
            db_session,
            lambda: make_card(submitted_at=_now(), submitted_by=user, submitted_by_name="Admin A"),
        )
        == "ck_stock_count_execution_groups_submitted_has_responsible"
    )
