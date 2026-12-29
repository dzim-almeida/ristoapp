"""stock_count: record the validation decisions in the trail (Stock-Count 28)

The validation writes one "surplus_accepted" event per surplus accepted above the tolerance and one
"label_returned" event per used label found and returned, before the "validated" event.

Revision ID: b3d81f0c6a27
Revises: 37914b890e16
Create Date: 2026-12-03 18:30:00.000000

"""
from typing import Sequence, Union

from alembic import op


# revision identifiers, used by Alembic.
revision: str = 'b3d81f0c6a27'
down_revision: Union[str, Sequence[str], None] = '37914b890e16'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

_EVENTS = (
    "'started', 'submitted', 'assigned', 'item_excluded', 'cancelled', 'recount_requested', 'validated',"
    " 'day_cancelled', 'reversed'"
)


def upgrade() -> None:
    """Upgrade schema."""
    op.drop_constraint(op.f('ck_stock_count_events_event_type_valid'), 'stock_count_events', type_='check')
    op.create_check_constraint(
        op.f('ck_stock_count_events_event_type_valid'), 'stock_count_events',
        f"event_type IN ({_EVENTS}, 'surplus_accepted', 'label_returned')",
    )


def downgrade() -> None:
    """Downgrade schema. Deletes the events of the two new types, which the old check refuses."""
    op.execute("DELETE FROM stock_count_events WHERE event_type IN ('surplus_accepted', 'label_returned')")
    op.drop_constraint(op.f('ck_stock_count_events_event_type_valid'), 'stock_count_events', type_='check')
    op.create_check_constraint(op.f('ck_stock_count_events_event_type_valid'), 'stock_count_events', f"event_type IN ({_EVENTS})")
