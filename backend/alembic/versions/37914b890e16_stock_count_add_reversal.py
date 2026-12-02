"""stock_count: add the reversal of a count (Stock-Count 17)

A completed count can be reversed as a whole: it stays completed, with who reversed it, when and
why, and a "reversed" event in its trail.

Revision ID: 37914b890e16
Revises: a6c2d9e47b15
Create Date: 2026-12-02 21:41:46.788286

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '37914b890e16'
down_revision: Union[str, Sequence[str], None] = 'a6c2d9e47b15'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

_EVENTS = (
    "'started', 'submitted', 'assigned', 'item_excluded', 'cancelled', 'recount_requested', 'validated', 'day_cancelled'"
)


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column('stock_count_executions', sa.Column('reversed_at', sa.DateTime(timezone=True), nullable=True))
    op.add_column('stock_count_executions', sa.Column('reversed_by', sa.UUID(), nullable=True))
    op.add_column('stock_count_executions', sa.Column('reversed_by_name', sa.String(length=150), nullable=True))
    op.add_column('stock_count_executions', sa.Column('reversal_reason', sa.String(length=500), nullable=True))
    op.create_foreign_key(
        op.f('fk_stock_count_executions_reversed_by_users'), 'stock_count_executions', 'users',
        ['reversed_by'], ['id'], ondelete='RESTRICT',
    )
    op.create_check_constraint(
        op.f('ck_stock_count_executions_reversal_consistent'), 'stock_count_executions',
        "(reversed_at IS NULL AND reversed_by IS NULL AND reversed_by_name IS NULL AND reversal_reason IS NULL)"
        " OR (reversed_at IS NOT NULL AND reversed_by IS NOT NULL AND reversed_by_name IS NOT NULL"
        " AND reversal_reason IS NOT NULL AND status = 'completed')",
    )
    op.drop_constraint(op.f('ck_stock_count_events_event_type_valid'), 'stock_count_events', type_='check')
    op.create_check_constraint(
        op.f('ck_stock_count_events_event_type_valid'), 'stock_count_events', f"event_type IN ({_EVENTS}, 'reversed')"
    )


def downgrade() -> None:
    """Downgrade schema. Fails while a "reversed" event exists, as the old check refuses it."""
    op.drop_constraint(op.f('ck_stock_count_events_event_type_valid'), 'stock_count_events', type_='check')
    op.create_check_constraint(op.f('ck_stock_count_events_event_type_valid'), 'stock_count_events', f"event_type IN ({_EVENTS})")
    op.drop_constraint(op.f('ck_stock_count_executions_reversal_consistent'), 'stock_count_executions', type_='check')
    op.drop_constraint(op.f('fk_stock_count_executions_reversed_by_users'), 'stock_count_executions', type_='foreignkey')
    op.drop_column('stock_count_executions', 'reversal_reason')
    op.drop_column('stock_count_executions', 'reversed_by_name')
    op.drop_column('stock_count_executions', 'reversed_by')
    op.drop_column('stock_count_executions', 'reversed_at')
