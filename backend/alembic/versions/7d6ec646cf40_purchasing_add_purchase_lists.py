"""purchasing: add purchase lists

Revision ID: 7d6ec646cf40
Revises: 345c6ac08893
Create Date: 2026-12-19 18:03:19.520978

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = '7d6ec646cf40'
down_revision: Union[str, Sequence[str], None] = '345c6ac08893'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema (Purchasing 10 §6.9). The purchases of wave 2 keep NULL in the new columns; no existing
    CHECK changes."""
    op.create_table('purchase_lists',
    sa.Column('name', sa.String(length=120), nullable=False),
    sa.Column('normalized_name', sa.String(length=120), nullable=False),
    sa.Column('description', sa.String(length=500), nullable=True),
    sa.Column('frequency', sa.String(length=10), nullable=False),
    sa.Column('weekdays', postgresql.ARRAY(sa.SmallInteger()), nullable=True),
    sa.Column('month_day', sa.SmallInteger(), nullable=True),
    sa.Column('starts_on', sa.Date(), nullable=False),
    sa.Column('timezone', sa.String(length=40), server_default=sa.text("'America/Sao_Paulo'"), nullable=False),
    sa.Column('status', sa.String(length=10), server_default=sa.text("'active'"), nullable=False),
    sa.Column('created_by_name', sa.String(length=150), nullable=False),
    sa.Column('updated_by_name', sa.String(length=150), nullable=False),
    sa.Column('id', sa.UUID(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('company_id', sa.UUID(), nullable=False),
    sa.Column('created_by', sa.UUID(), nullable=False),
    sa.CheckConstraint("(frequency = 'monthly') = (month_day IS NOT NULL) AND (month_day IS NULL OR month_day BETWEEN 1 AND 31)", name=op.f('ck_purchase_lists_month_day_match')),
    sa.CheckConstraint("(frequency = 'weekly') = (weekdays IS NOT NULL) AND (weekdays IS NULL OR (cardinality(weekdays) BETWEEN 1 AND 7 AND weekdays <@ ARRAY[1,2,3,4,5,6,7]::smallint[]))", name=op.f('ck_purchase_lists_weekdays_match')),
    sa.CheckConstraint("frequency IN ('daily', 'weekly', 'biweekly', 'monthly')", name=op.f('ck_purchase_lists_frequency_valid')),
    sa.CheckConstraint("name <> ''", name=op.f('ck_purchase_lists_name_not_blank')),
    sa.CheckConstraint("status IN ('active', 'inactive')", name=op.f('ck_purchase_lists_status_valid')),
    sa.ForeignKeyConstraint(['company_id'], ['companies.id'], name=op.f('fk_purchase_lists_company_id_companies'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['created_by'], ['users.id'], name=op.f('fk_purchase_lists_created_by_users'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_purchase_lists')),
    sa.UniqueConstraint('company_id', 'id', name='uq_purchase_lists_company_id'),
    sa.UniqueConstraint('company_id', 'normalized_name', name='uq_purchase_lists_company_name')
    )
    op.create_index(op.f('ix_purchase_lists_company_id'), 'purchase_lists', ['company_id'], unique=False)
    op.create_index('ix_purchase_lists_company_status', 'purchase_lists', ['company_id', 'status'], unique=False)
    op.create_table('purchase_list_items',
    sa.Column('list_id', sa.UUID(), nullable=False),
    sa.Column('position', sa.Integer(), nullable=False),
    sa.Column('item_id', sa.UUID(), nullable=False),
    sa.Column('id', sa.UUID(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('company_id', sa.UUID(), nullable=False),
    sa.CheckConstraint('position >= 0', name=op.f('ck_purchase_list_items_position_not_negative')),
    sa.ForeignKeyConstraint(['company_id', 'item_id'], ['inventory_items.company_id', 'inventory_items.id'], name='fk_purchase_list_items_item_inventory_items', ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['company_id', 'list_id'], ['purchase_lists.company_id', 'purchase_lists.id'], name='fk_purchase_list_items_list_purchase_lists', ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['company_id'], ['companies.id'], name=op.f('fk_purchase_list_items_company_id_companies'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_purchase_list_items')),
    sa.UniqueConstraint('list_id', 'item_id', name='uq_purchase_list_items_list_item'),
    sa.UniqueConstraint('list_id', 'position', name='uq_purchase_list_items_list_position')
    )
    op.create_index(op.f('ix_purchase_list_items_company_id'), 'purchase_list_items', ['company_id'], unique=False)
    op.create_index('ix_purchase_list_items_company_item', 'purchase_list_items', ['company_id', 'item_id'], unique=False)
    op.create_index('ix_purchase_items_company_supplier', 'purchase_items', ['company_id', 'supplier_id'], unique=False, postgresql_where=sa.text('supplier_id IS NOT NULL'))
    op.create_index('ix_purchase_receipts_company_active_received', 'purchase_receipts', ['company_id', 'received_at'], unique=False, postgresql_where=sa.text("status = 'active'"))
    op.add_column('purchases', sa.Column('source_list_id', sa.UUID(), nullable=True))
    op.add_column('purchases', sa.Column('source_list_name', sa.String(length=120), nullable=True))
    op.create_index('ix_purchases_company_placed', 'purchases', ['company_id', 'placed_at'], unique=False, postgresql_where=sa.text('placed_at IS NOT NULL'))
    op.create_index('ix_purchases_company_source_list', 'purchases', ['company_id', 'source_list_id'], unique=False, postgresql_where=sa.text('source_list_id IS NOT NULL'))
    op.create_foreign_key('fk_purchases_source_list_purchase_lists', 'purchases', 'purchase_lists', ['company_id', 'source_list_id'], ['company_id', 'id'], ondelete='RESTRICT')
    # Autogenerate does not see CHECK constraints
    op.create_check_constraint(op.f('ck_purchases_source_list_copy'), 'purchases', 'source_list_id IS NULL OR source_list_name IS NOT NULL')


def downgrade() -> None:
    """Downgrade schema. Deletes every list; the purchases stay and lose their origin."""
    op.drop_constraint(op.f('ck_purchases_source_list_copy'), 'purchases', type_='check')
    op.drop_constraint('fk_purchases_source_list_purchase_lists', 'purchases', type_='foreignkey')
    op.drop_index('ix_purchases_company_source_list', table_name='purchases', postgresql_where=sa.text('source_list_id IS NOT NULL'))
    op.drop_index('ix_purchases_company_placed', table_name='purchases', postgresql_where=sa.text('placed_at IS NOT NULL'))
    op.drop_column('purchases', 'source_list_name')
    op.drop_column('purchases', 'source_list_id')
    op.drop_index('ix_purchase_receipts_company_active_received', table_name='purchase_receipts', postgresql_where=sa.text("status = 'active'"))
    op.drop_index('ix_purchase_items_company_supplier', table_name='purchase_items', postgresql_where=sa.text('supplier_id IS NOT NULL'))
    op.drop_index('ix_purchase_list_items_company_item', table_name='purchase_list_items')
    op.drop_index(op.f('ix_purchase_list_items_company_id'), table_name='purchase_list_items')
    op.drop_table('purchase_list_items')
    op.drop_index('ix_purchase_lists_company_status', table_name='purchase_lists')
    op.drop_index(op.f('ix_purchase_lists_company_id'), table_name='purchase_lists')
    op.drop_table('purchase_lists')
