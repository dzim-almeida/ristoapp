"""stock_count: add the cut and what the validation writes (Stock-Count 16)

The cut of a count is its first submission (count decision 119): the existing counts take their
submission. The validation now writes the ledger, and keeps on the count what it wrote.

Revision ID: a6c2d9e47b15
Revises: e7b31c9d4f02
Create Date: 2026-12-02 12:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'a6c2d9e47b15'
down_revision: Union[str, Sequence[str], None] = 'e7b31c9d4f02'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column('stock_count_executions', sa.Column('cut_at', sa.DateTime(timezone=True), nullable=True))
    op.add_column('stock_count_executions', sa.Column('completeness', sa.String(length=10), nullable=True))
    op.add_column('stock_count_executions', sa.Column('missing_items', sa.Integer(), nullable=True))
    op.execute("UPDATE stock_count_executions SET cut_at = submitted_at WHERE submitted_at IS NOT NULL")
    op.create_check_constraint(
        op.f('ck_stock_count_executions_completeness_valid'), 'stock_count_executions',
        "completeness IS NULL OR completeness IN ('complete', 'partial')",
    )
    op.create_check_constraint(
        op.f('ck_stock_count_executions_missing_items_consistent'), 'stock_count_executions',
        '(completeness IS NULL) = (missing_items IS NULL) AND missing_items >= 0',
    )

    op.add_column('stock_count_items', sa.Column('tolerance', sa.Numeric(precision=20, scale=4), nullable=True))
    op.add_column('stock_count_items', sa.Column('surplus_status', sa.String(length=20), nullable=True))
    op.add_column('stock_count_items', sa.Column('surplus_reason', sa.String(length=500), nullable=True))
    op.add_column('stock_count_items', sa.Column('written_quantity', sa.Numeric(precision=20, scale=4), nullable=True))
    op.add_column('stock_count_items', sa.Column('written_value', sa.Numeric(precision=14, scale=2), nullable=True))
    op.create_check_constraint(
        op.f('ck_stock_count_items_surplus_status_valid'), 'stock_count_items',
        "surplus_status IS NULL OR surplus_status IN ('within_tolerance', 'accepted')",
    )
    op.create_check_constraint(
        op.f('ck_stock_count_items_surplus_reason_consistent'), 'stock_count_items',
        "(surplus_status = 'accepted') = (surplus_reason IS NOT NULL)",
    )
    op.create_check_constraint(
        op.f('ck_stock_count_items_written_consistent'), 'stock_count_items',
        '(written_quantity IS NULL) = (written_value IS NULL)',
    )
    op.create_check_constraint(op.f('ck_stock_count_items_tolerance_not_negative'), 'stock_count_items', 'tolerance >= 0')

    op.add_column('stock_count_labels', sa.Column('outcome', sa.String(length=20), nullable=True))
    op.add_column('stock_count_labels', sa.Column('outcome_quantity', sa.Numeric(precision=20, scale=4), nullable=True))
    op.add_column('stock_count_labels', sa.Column('outcome_reason', sa.String(length=500), nullable=True))
    op.add_column('stock_count_labels', sa.Column('returned_by_name', sa.String(length=150), nullable=True))
    op.create_check_constraint(
        op.f('ck_stock_count_labels_outcome_valid'), 'stock_count_labels',
        "outcome IS NULL OR outcome IN ('missing', 'found_returned', 'found_justified', 'pot')",
    )
    op.create_check_constraint(
        op.f('ck_stock_count_labels_outcome_consistent'), 'stock_count_labels',
        "(outcome IS NULL) = (outcome_quantity IS NULL) AND (outcome = 'found_justified') = (outcome_reason IS NOT NULL)",
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_constraint(op.f('ck_stock_count_labels_outcome_consistent'), 'stock_count_labels', type_='check')
    op.drop_constraint(op.f('ck_stock_count_labels_outcome_valid'), 'stock_count_labels', type_='check')
    op.drop_column('stock_count_labels', 'returned_by_name')
    op.drop_column('stock_count_labels', 'outcome_reason')
    op.drop_column('stock_count_labels', 'outcome_quantity')
    op.drop_column('stock_count_labels', 'outcome')

    op.drop_constraint(op.f('ck_stock_count_items_tolerance_not_negative'), 'stock_count_items', type_='check')
    op.drop_constraint(op.f('ck_stock_count_items_written_consistent'), 'stock_count_items', type_='check')
    op.drop_constraint(op.f('ck_stock_count_items_surplus_reason_consistent'), 'stock_count_items', type_='check')
    op.drop_constraint(op.f('ck_stock_count_items_surplus_status_valid'), 'stock_count_items', type_='check')
    op.drop_column('stock_count_items', 'written_value')
    op.drop_column('stock_count_items', 'written_quantity')
    op.drop_column('stock_count_items', 'surplus_reason')
    op.drop_column('stock_count_items', 'surplus_status')
    op.drop_column('stock_count_items', 'tolerance')

    op.drop_constraint(op.f('ck_stock_count_executions_missing_items_consistent'), 'stock_count_executions', type_='check')
    op.drop_constraint(op.f('ck_stock_count_executions_completeness_valid'), 'stock_count_executions', type_='check')
    op.drop_column('stock_count_executions', 'missing_items')
    op.drop_column('stock_count_executions', 'completeness')
    op.drop_column('stock_count_executions', 'cut_at')
