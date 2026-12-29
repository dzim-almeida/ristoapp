"""stock_count: closing cycles and late counts (Stock-Count 29; ADR-003 §8)

Adds the kind of a count (closing, regular, late), the link of a late count to its closing and the
items each closing required with who measured them. The existing counts are classified (D6): a
scope `all` or a routine of every item is a closing; a completed closing gets one row per item
(measured by itself when counted and not reversed). The downgrade drops the table, the indexes and
the columns; the counts themselves stay.

Revision ID: 92cabb983d32
Revises: 76c98ea50f7d
Create Date: 2026-12-06 21:53:22.342378

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '92cabb983d32'
down_revision: Union[str, Sequence[str], None] = '76c98ea50f7d'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table('stock_count_closing_items',
    sa.Column('closing_execution_id', sa.UUID(), nullable=False),
    sa.Column('count_item_id', sa.UUID(), nullable=False),
    sa.Column('item_id', sa.UUID(), nullable=False),
    sa.Column('measured_by_execution_id', sa.UUID(), nullable=True),
    sa.Column('id', sa.UUID(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('company_id', sa.UUID(), nullable=False),
    sa.ForeignKeyConstraint(['closing_execution_id'], ['stock_count_executions.id'], name=op.f('fk_stock_count_closing_items_closing_execution_id_stock_count_executions'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['company_id'], ['companies.id'], name=op.f('fk_stock_count_closing_items_company_id_companies'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['count_item_id'], ['stock_count_items.id'], name=op.f('fk_stock_count_closing_items_count_item_id_stock_count_items'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['item_id'], ['inventory_items.id'], name=op.f('fk_stock_count_closing_items_item_id_inventory_items'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['measured_by_execution_id'], ['stock_count_executions.id'], name=op.f('fk_stock_count_closing_items_measured_by_execution_id_stock_count_executions'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_stock_count_closing_items')),
    sa.UniqueConstraint('closing_execution_id', 'item_id', name='uq_stock_count_closing_items_closing_item')
    )
    op.create_index(op.f('ix_stock_count_closing_items_company_id'), 'stock_count_closing_items', ['company_id'], unique=False)
    op.create_index('ix_stock_count_closing_items_company_item', 'stock_count_closing_items', ['company_id', 'item_id'], unique=False)
    op.add_column('stock_count_executions', sa.Column('kind', sa.String(length=10), server_default=sa.text("'regular'"), nullable=False))
    op.add_column('stock_count_executions', sa.Column('closing_execution_id', sa.UUID(), nullable=True))
    # D6: classify what exists. Only the oldest open closing of a company stays a closing, so the
    # unique index below can be built over data written before the rule existed
    op.execute("""
        UPDATE stock_count_executions e SET kind = 'closing'
        WHERE e.scope = 'all'
           OR EXISTS (SELECT 1 FROM stock_count_routines r WHERE r.id = e.routine_id AND r.all_items)
    """)
    op.execute("""
        UPDATE stock_count_executions e SET kind = 'regular'
        WHERE e.kind = 'closing' AND e.status IN ('in_progress', 'awaiting_validation') AND EXISTS (
            SELECT 1 FROM stock_count_executions o
            WHERE o.company_id = e.company_id AND o.kind = 'closing'
              AND o.status IN ('in_progress', 'awaiting_validation')
              AND (o.created_at, o.id) < (e.created_at, e.id)
        )
    """)
    op.execute("""
        INSERT INTO stock_count_closing_items (company_id, closing_execution_id, count_item_id, item_id, measured_by_execution_id)
        SELECT i.company_id, e.id, i.id, i.item_id,
               CASE WHEN i.status = 'counted' AND e.reversed_at IS NULL THEN e.id END
        FROM stock_count_items i JOIN stock_count_executions e ON e.id = i.execution_id
        WHERE e.kind = 'closing' AND e.status = 'completed'
    """)
    op.create_check_constraint(op.f('ck_stock_count_executions_kind_valid'), 'stock_count_executions', "kind IN ('closing', 'regular', 'late')")
    op.create_index('uq_stock_count_executions_open_closing', 'stock_count_executions', ['company_id'], unique=True, postgresql_where=sa.text("kind = 'closing' AND status IN ('in_progress', 'awaiting_validation')"))
    op.create_index('uq_stock_count_executions_open_late', 'stock_count_executions', ['closing_execution_id'], unique=True, postgresql_where=sa.text("closing_execution_id IS NOT NULL AND status IN ('draft', 'in_progress', 'awaiting_validation')"))
    op.create_foreign_key(op.f('fk_stock_count_executions_closing_execution_id_stock_count_executions'), 'stock_count_executions', 'stock_count_executions', ['closing_execution_id'], ['id'], ondelete='RESTRICT')
    op.create_check_constraint(op.f('ck_stock_count_executions_late_consistent'), 'stock_count_executions', "(kind = 'late') = (closing_execution_id IS NOT NULL) AND closing_execution_id IS DISTINCT FROM id")


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_constraint(op.f('ck_stock_count_executions_late_consistent'), 'stock_count_executions', type_='check')
    op.drop_constraint(op.f('ck_stock_count_executions_kind_valid'), 'stock_count_executions', type_='check')
    op.drop_constraint(op.f('fk_stock_count_executions_closing_execution_id_stock_count_executions'), 'stock_count_executions', type_='foreignkey')
    op.drop_index('uq_stock_count_executions_open_late', table_name='stock_count_executions', postgresql_where=sa.text("closing_execution_id IS NOT NULL AND status IN ('draft', 'in_progress', 'awaiting_validation')"))
    op.drop_index('uq_stock_count_executions_open_closing', table_name='stock_count_executions', postgresql_where=sa.text("kind = 'closing' AND status IN ('in_progress', 'awaiting_validation')"))
    op.drop_column('stock_count_executions', 'closing_execution_id')
    op.drop_column('stock_count_executions', 'kind')
    op.drop_index('ix_stock_count_closing_items_company_item', table_name='stock_count_closing_items')
    op.drop_index(op.f('ix_stock_count_closing_items_company_id'), table_name='stock_count_closing_items')
    op.drop_table('stock_count_closing_items')
