"""inventory: drop reservations and separations (Stock-Count 22; count decisions 88 and 101)

The production order no longer reserves stock and the separation is gone. A separated label is
still in the balance of its lot (the separation never touched the ledger), so it goes back to
"stored". The downgrade recreates both tables empty and the old label check: the rows dropped
here do not come back.

Revision ID: 76c98ea50f7d
Revises: b3d81f0c6a27
Create Date: 2026-12-04 17:01:06.535725

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '76c98ea50f7d'
down_revision: Union[str, Sequence[str], None] = 'b3d81f0c6a27'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

PORTION_STATUSES = "status IN ('stored', 'used', 'replaced', 'label_pending')"
OLD_PORTION_STATUSES = "status IN ('stored', 'separated', 'used', 'replaced', 'label_pending')"


def upgrade() -> None:
    op.execute("UPDATE stock_lot_portions SET status = 'stored' WHERE status = 'separated'")
    op.drop_constraint(op.f('ck_stock_lot_portions_status_valid'), 'stock_lot_portions', type_='check')
    op.create_check_constraint(op.f('ck_stock_lot_portions_status_valid'), 'stock_lot_portions', PORTION_STATUSES)
    # The indexes go with their tables
    op.drop_table('stock_separations')
    op.drop_table('stock_reservations')


def downgrade() -> None:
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

    op.drop_constraint(op.f('ck_stock_lot_portions_status_valid'), 'stock_lot_portions', type_='check')
    op.create_check_constraint(op.f('ck_stock_lot_portions_status_valid'), 'stock_lot_portions', OLD_PORTION_STATUSES)
