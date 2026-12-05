"""stock_count: add execution closing day (Stock-Count 31; dashboard decisions 63 to 67)

The last day a count stands for, declared on its first submission. No backfill: a count without
it reads the operational day of its cut (closing_day_of). The downgrade drops the column.

Revision ID: 7bc732d4d19a
Revises: 7ae5f156f43e
Create Date: 2026-12-05 13:32:18.593599

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '7bc732d4d19a'
down_revision: Union[str, Sequence[str], None] = '7ae5f156f43e'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column('stock_count_executions', sa.Column('closing_day', sa.Date(), nullable=True))
    op.create_check_constraint(
        op.f('ck_stock_count_executions_closing_day_after_cut'),
        'stock_count_executions',
        'closing_day IS NULL OR cut_at IS NOT NULL',
    )


def downgrade() -> None:
    # The check goes with its column
    op.drop_column('stock_count_executions', 'closing_day')
