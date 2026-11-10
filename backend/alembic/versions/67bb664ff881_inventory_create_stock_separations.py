"""inventory: create stock separations (Inventory 18; production decisions 59 to 64 and 80)

The separated part of a lot (or of the unlotted balance): read by QR or code, ready for
the production orders. No ledger line; the item balance does not change.

Revision ID: 67bb664ff881
Revises: 3ce6e0259042
Create Date: 2026-11-05 18:25:02.085098

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '67bb664ff881'
down_revision: Union[str, Sequence[str], None] = '3ce6e0259042'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table('stock_separations',
    sa.Column('item_id', sa.UUID(), nullable=False),
    sa.Column('lot_id', sa.UUID(), nullable=True),
    sa.Column('portion_id', sa.UUID(), nullable=True),
    sa.Column('quantity', sa.Numeric(precision=20, scale=4), nullable=False),
    sa.Column('remaining', sa.Numeric(precision=20, scale=4), nullable=False),
    sa.Column('status', sa.String(length=10), server_default=sa.text("'active'"), nullable=False),
    sa.Column('created_by_name', sa.String(length=150), nullable=False),
    sa.Column('closed_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('id', sa.UUID(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('company_id', sa.UUID(), nullable=False),
    sa.Column('created_by', sa.UUID(), nullable=False),
    sa.CheckConstraint("(status = 'active') = (closed_at IS NULL)", name=op.f('ck_stock_separations_closed_when_not_active')),
    sa.CheckConstraint("status = 'active' OR remaining = 0", name=op.f('ck_stock_separations_closed_without_remaining')),
    sa.CheckConstraint("status IN ('active', 'returned', 'consumed', 'lost')", name=op.f('ck_stock_separations_status_valid')),
    sa.CheckConstraint('quantity > 0 AND remaining >= 0 AND remaining <= quantity', name=op.f('ck_stock_separations_quantities_valid')),
    sa.ForeignKeyConstraint(['company_id'], ['companies.id'], name=op.f('fk_stock_separations_company_id_companies'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['created_by'], ['users.id'], name=op.f('fk_stock_separations_created_by_users'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['item_id'], ['inventory_items.id'], name=op.f('fk_stock_separations_item_id_inventory_items'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['lot_id'], ['stock_lots.id'], name=op.f('fk_stock_separations_lot_id_stock_lots'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['portion_id'], ['stock_lot_portions.id'], name=op.f('fk_stock_separations_portion_id_stock_lot_portions'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_stock_separations'))
    )
    op.create_index('ix_stock_separations_active', 'stock_separations', ['company_id', 'item_id'], unique=False, postgresql_where=sa.text("status = 'active'"))
    op.create_index(op.f('ix_stock_separations_company_id'), 'stock_separations', ['company_id'], unique=False)
    op.create_index('ix_stock_separations_lot', 'stock_separations', ['lot_id'], unique=False, postgresql_where=sa.text("status = 'active'"))


def downgrade() -> None:
    op.execute(
        "DO $$ BEGIN IF EXISTS (SELECT 1 FROM stock_separations) "
        "THEN RAISE EXCEPTION 'separations exist; refusing to downgrade'; END IF; END $$"
    )
    op.drop_index('ix_stock_separations_lot', table_name='stock_separations', postgresql_where=sa.text("status = 'active'"))
    op.drop_index(op.f('ix_stock_separations_company_id'), table_name='stock_separations')
    op.drop_index('ix_stock_separations_active', table_name='stock_separations', postgresql_where=sa.text("status = 'active'"))
    op.drop_table('stock_separations')
