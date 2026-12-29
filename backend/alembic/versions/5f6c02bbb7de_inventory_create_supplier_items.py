"""inventory: create supplier items

Revision ID: 5f6c02bbb7de
Revises: 285bc109e4a9
Create Date: 2026-12-18 16:57:57.050785

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '5f6c02bbb7de'
down_revision: Union[str, Sequence[str], None] = '285bc109e4a9'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    # First: the target of the composite foreign keys below (no data to check, id is already unique)
    op.create_unique_constraint('uq_inventory_items_company_id', 'inventory_items', ['company_id', 'id'])
    op.create_table('supplier_items',
    sa.Column('supplier_id', sa.UUID(), nullable=False),
    sa.Column('item_id', sa.UUID(), nullable=False),
    sa.Column('price', sa.Numeric(precision=20, scale=8), nullable=True),
    sa.Column('price_source', sa.String(length=20), nullable=True),
    sa.Column('price_movement_id', sa.UUID(), nullable=True),
    sa.Column('price_updated_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('id', sa.UUID(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('company_id', sa.UUID(), nullable=False),
    sa.Column('created_by', sa.UUID(), nullable=False),
    sa.CheckConstraint("price_source IS NULL OR price_source IN ('manual', 'entry', 'reversal', 'base_unit_change')", name=op.f('ck_supplier_items_price_source_valid')),
    sa.CheckConstraint('(price_source IS NULL) = (price_updated_at IS NULL)', name=op.f('ck_supplier_items_price_change_consistent')),
    sa.CheckConstraint('price IS NULL OR price > 0', name=op.f('ck_supplier_items_price_positive')),
    sa.ForeignKeyConstraint(['company_id', 'item_id'], ['inventory_items.company_id', 'inventory_items.id'], name='fk_supplier_items_item_inventory_items', ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['company_id', 'supplier_id'], ['suppliers.company_id', 'suppliers.id'], name='fk_supplier_items_supplier_suppliers', ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['company_id'], ['companies.id'], name=op.f('fk_supplier_items_company_id_companies'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['created_by'], ['users.id'], name=op.f('fk_supplier_items_created_by_users'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_supplier_items')),
    sa.UniqueConstraint('supplier_id', 'item_id', name='uq_supplier_items_supplier_item')
    )
    op.create_index(op.f('ix_supplier_items_company_id'), 'supplier_items', ['company_id'], unique=False)
    op.create_index('ix_supplier_items_company_item', 'supplier_items', ['company_id', 'item_id'], unique=False)
    op.create_table('supplier_price_history',
    sa.Column('supplier_id', sa.UUID(), nullable=False),
    sa.Column('item_id', sa.UUID(), nullable=False),
    sa.Column('price', sa.Numeric(precision=20, scale=8), nullable=True),
    sa.Column('source', sa.String(length=20), nullable=False),
    sa.Column('movement_id', sa.UUID(), nullable=True),
    sa.Column('actor_name', sa.String(length=150), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('id', sa.UUID(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('company_id', sa.UUID(), nullable=False),
    sa.Column('created_by', sa.UUID(), nullable=False),
    sa.CheckConstraint("source IN ('manual', 'entry', 'reversal', 'base_unit_change')", name=op.f('ck_supplier_price_history_source_valid')),
    sa.CheckConstraint('price IS NULL OR price > 0', name=op.f('ck_supplier_price_history_price_positive')),
    sa.ForeignKeyConstraint(['company_id', 'item_id'], ['inventory_items.company_id', 'inventory_items.id'], name='fk_supplier_price_history_item_inventory_items', ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['company_id', 'supplier_id'], ['suppliers.company_id', 'suppliers.id'], name='fk_supplier_price_history_supplier_suppliers', ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['company_id'], ['companies.id'], name=op.f('fk_supplier_price_history_company_id_companies'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['created_by'], ['users.id'], name=op.f('fk_supplier_price_history_created_by_users'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_supplier_price_history'))
    )
    op.create_index(op.f('ix_supplier_price_history_company_id'), 'supplier_price_history', ['company_id'], unique=False)
    op.create_index('ix_supplier_price_history_pair', 'supplier_price_history', ['company_id', 'supplier_id', 'item_id', 'created_at'], unique=False)


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_index('ix_supplier_price_history_pair', table_name='supplier_price_history')
    op.drop_index(op.f('ix_supplier_price_history_company_id'), table_name='supplier_price_history')
    op.drop_table('supplier_price_history')
    op.drop_index('ix_supplier_items_company_item', table_name='supplier_items')
    op.drop_index(op.f('ix_supplier_items_company_id'), table_name='supplier_items')
    op.drop_table('supplier_items')
    op.drop_constraint('uq_inventory_items_company_id', 'inventory_items', type_='unique')
