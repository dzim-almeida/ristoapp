"""inventory: create stock reservations (Inventory 14; production decision 4)

Stock promised to a production order, outside the ledger. reference_id has no foreign key:
the inventory does not know the production tables.

Revision ID: ac82920afc5f
Revises: 10a128b0c920
Create Date: 2026-10-29 20:19:12.281340

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'ac82920afc5f'
down_revision: Union[str, Sequence[str], None] = '10a128b0c920'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table('stock_reservations',
    sa.Column('item_id', sa.UUID(), nullable=False),
    sa.Column('quantity', sa.Numeric(precision=20, scale=4), nullable=False),
    sa.Column('status', sa.String(length=10), server_default=sa.text("'active'"), nullable=False),
    sa.Column('origin', sa.String(length=20), nullable=False),
    sa.Column('reference_id', sa.UUID(), nullable=False),
    sa.Column('reference_code', sa.String(length=30), nullable=False),
    sa.Column('settled_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('id', sa.UUID(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('company_id', sa.UUID(), nullable=False),
    sa.Column('created_by', sa.UUID(), nullable=False),
    sa.CheckConstraint("(status = 'active') = (settled_at IS NULL)", name=op.f('ck_stock_reservations_settled_when_not_active')),
    sa.CheckConstraint("origin IN ('production')", name=op.f('ck_stock_reservations_origin_valid')),
    sa.CheckConstraint("status IN ('active', 'released', 'consumed')", name=op.f('ck_stock_reservations_status_valid')),
    sa.CheckConstraint('quantity > 0', name=op.f('ck_stock_reservations_quantity_positive')),
    sa.ForeignKeyConstraint(['company_id'], ['companies.id'], name=op.f('fk_stock_reservations_company_id_companies'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['created_by'], ['users.id'], name=op.f('fk_stock_reservations_created_by_users'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['item_id'], ['inventory_items.id'], name=op.f('fk_stock_reservations_item_id_inventory_items'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_stock_reservations')),
    sa.UniqueConstraint('company_id', 'reference_id', 'item_id', name='uq_stock_reservations_reference_item')
    )
    op.create_index('ix_stock_reservations_active_item', 'stock_reservations', ['company_id', 'item_id'], unique=False, postgresql_where=sa.text("status = 'active'"))
    op.create_index(op.f('ix_stock_reservations_company_id'), 'stock_reservations', ['company_id'], unique=False)
    op.create_index('ix_stock_reservations_company_reference', 'stock_reservations', ['company_id', 'reference_id'], unique=False)


def downgrade() -> None:
    op.drop_index('ix_stock_reservations_company_reference', table_name='stock_reservations')
    op.drop_index(op.f('ix_stock_reservations_company_id'), table_name='stock_reservations')
    op.drop_index('ix_stock_reservations_active_item', table_name='stock_reservations', postgresql_where=sa.text("status = 'active'"))
    op.drop_table('stock_reservations')
