"""stock_count: event of a reopened card (Stock-Count 71)

Adds `card_reopened` to the types of the trail. No existing row changes.

Revision ID: a7d2c9f4b1e3
Revises: 704806558b05
Create Date: 2026-12-31 12:00:00.000000

"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op


# revision identifiers, used by Alembic.
revision: str = 'a7d2c9f4b1e3'
down_revision: Union[str, Sequence[str], None] = '704806558b05'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

_EVENTS = (
    "'started', 'submitted', 'assigned', 'item_excluded', 'cancelled', 'recount_requested', 'validated',"
    " 'day_cancelled', 'reversed', 'surplus_accepted', 'label_returned', 'pot_accepted', 'sales_day_set'"
)
_EVENT_CHECK = 'ck_stock_count_events_event_type_valid'


def upgrade() -> None:
    """Upgrade schema."""
    op.drop_constraint(op.f(_EVENT_CHECK), 'stock_count_events', type_='check')
    op.create_check_constraint(op.f(_EVENT_CHECK), 'stock_count_events', f"event_type IN ({_EVENTS}, 'card_reopened')")


def downgrade() -> None:
    """Downgrade schema. Refuses while a reopening is recorded: the trail would lose it."""
    recorded = op.get_bind().execute(
        sa.text("SELECT count(*) FROM stock_count_events WHERE event_type = 'card_reopened'")
    ).scalar_one()
    if recorded:
        raise RuntimeError("Cannot downgrade: there are reopened cards in the trail. Those events would be lost.")
    op.drop_constraint(op.f(_EVENT_CHECK), 'stock_count_events', type_='check')
    op.create_check_constraint(op.f(_EVENT_CHECK), 'stock_count_events', f"event_type IN ({_EVENTS})")
