"""stock_count: last sales day of a closing (Stock-Count 59 §6.1; sales decisions 205 to 211)

A nullable column, the rule that only a closing has it, and the `sales_day_set` event of the trail. No
existing row changes.

Revision ID: c8ffefdd8a8c
Revises: e212c5a97d18
Create Date: 2026-12-30 23:45:12.987683

"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op


# revision identifiers, used by Alembic.
revision: str = 'c8ffefdd8a8c'
down_revision: Union[str, Sequence[str], None] = 'e212c5a97d18'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

_EVENTS = (
    "'started', 'submitted', 'assigned', 'item_excluded', 'cancelled', 'recount_requested', 'validated',"
    " 'day_cancelled', 'reversed', 'surplus_accepted', 'label_returned', 'pot_accepted'"
)
_EVENT_CHECK = 'ck_stock_count_events_event_type_valid'
_DAY_CHECK = 'ck_stock_count_executions_sales_day_only_closing'


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column('stock_count_executions', sa.Column('last_sales_day', sa.Date(), nullable=True))
    op.create_check_constraint(
        op.f(_DAY_CHECK), 'stock_count_executions', "last_sales_day IS NULL OR kind = 'closing'"
    )
    op.drop_constraint(op.f(_EVENT_CHECK), 'stock_count_events', type_='check')
    op.create_check_constraint(op.f(_EVENT_CHECK), 'stock_count_events', f"event_type IN ({_EVENTS}, 'sales_day_set')")


def downgrade() -> None:
    """Downgrade schema. Refuses while a day was recorded: the column and its events would be lost."""
    connection = op.get_bind()
    recorded = connection.execute(
        sa.text(
            "SELECT (SELECT count(*) FROM stock_count_executions WHERE last_sales_day IS NOT NULL)"
            " + (SELECT count(*) FROM stock_count_events WHERE event_type = 'sales_day_set')"
        )
    ).scalar_one()
    if recorded:
        raise RuntimeError(
            "Cannot downgrade: closings have a last day of sales recorded (column or sales_day_set events)."
            " Those rows would be lost."
        )
    op.drop_constraint(op.f(_EVENT_CHECK), 'stock_count_events', type_='check')
    op.create_check_constraint(op.f(_EVENT_CHECK), 'stock_count_events', f"event_type IN ({_EVENTS})")
    op.drop_constraint(op.f(_DAY_CHECK), 'stock_count_executions', type_='check')
    op.drop_column('stock_count_executions', 'last_sales_day')
