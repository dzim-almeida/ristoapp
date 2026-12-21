"""purchasing: create purchases

Revision ID: 345c6ac08893
Revises: d301118bfa41
Create Date: 2026-12-18 22:17:33.693074

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '345c6ac08893'
down_revision: Union[str, Sequence[str], None] = 'd301118bfa41'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table('purchase_counters',
    sa.Column('company_id', sa.UUID(), nullable=False),
    sa.Column('last_number', sa.Integer(), nullable=False),
    sa.ForeignKeyConstraint(['company_id'], ['companies.id'], name=op.f('fk_purchase_counters_company_id_companies'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('company_id', name=op.f('pk_purchase_counters'))
    )
    op.create_table('purchases',
    sa.Column('code_number', sa.Integer(), nullable=False),
    sa.Column('name', sa.String(length=120), nullable=False),
    sa.Column('normalized_name', sa.String(length=120), nullable=False),
    sa.Column('description', sa.String(length=500), nullable=True),
    sa.Column('status', sa.String(length=12), nullable=False),
    sa.Column('created_by_name', sa.String(length=150), nullable=False),
    sa.Column('placed_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('placed_by', sa.UUID(), nullable=True),
    sa.Column('placed_by_name', sa.String(length=150), nullable=True),
    sa.Column('estimated_total', sa.Numeric(precision=14, scale=2), nullable=True),
    sa.Column('completed_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('cancelled_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('cancelled_by', sa.UUID(), nullable=True),
    sa.Column('cancelled_by_name', sa.String(length=150), nullable=True),
    sa.Column('cancel_reason', sa.String(length=500), nullable=True),
    sa.Column('id', sa.UUID(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('company_id', sa.UUID(), nullable=False),
    sa.Column('created_by', sa.UUID(), nullable=False),
    sa.CheckConstraint("(status = 'draft' AND placed_at IS NULL AND placed_by IS NULL AND placed_by_name IS NULL AND completed_at IS NULL AND cancelled_at IS NULL AND cancelled_by IS NULL AND cancelled_by_name IS NULL AND cancel_reason IS NULL) OR (status = 'placed' AND placed_at IS NOT NULL AND placed_by IS NOT NULL AND placed_by_name IS NOT NULL AND estimated_total IS NOT NULL AND completed_at IS NULL AND cancelled_at IS NULL AND cancelled_by IS NULL AND cancelled_by_name IS NULL AND cancel_reason IS NULL) OR (status = 'completed' AND placed_at IS NOT NULL AND placed_by IS NOT NULL AND placed_by_name IS NOT NULL AND completed_at IS NOT NULL AND cancelled_at IS NULL AND cancelled_by IS NULL AND cancelled_by_name IS NULL AND cancel_reason IS NULL) OR (status = 'cancelled' AND cancelled_at IS NOT NULL AND cancelled_by IS NOT NULL AND cancelled_by_name IS NOT NULL AND cancel_reason IS NOT NULL)", name=op.f('ck_purchases_status_columns')),
    sa.CheckConstraint("name <> ''", name=op.f('ck_purchases_name_not_blank')),
    sa.CheckConstraint("status IN ('draft', 'placed', 'completed', 'cancelled')", name=op.f('ck_purchases_status_valid')),
    sa.ForeignKeyConstraint(['cancelled_by'], ['users.id'], name=op.f('fk_purchases_cancelled_by_users'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['company_id'], ['companies.id'], name=op.f('fk_purchases_company_id_companies'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['created_by'], ['users.id'], name=op.f('fk_purchases_created_by_users'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['placed_by'], ['users.id'], name=op.f('fk_purchases_placed_by_users'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_purchases')),
    sa.UniqueConstraint('company_id', 'code_number', name='uq_purchases_company_code'),
    sa.UniqueConstraint('company_id', 'id', name='uq_purchases_company_id')
    )
    op.create_index('ix_purchases_company_created', 'purchases', ['company_id', 'created_at'], unique=False)
    op.create_index(op.f('ix_purchases_company_id'), 'purchases', ['company_id'], unique=False)
    op.create_index('ix_purchases_company_status_created', 'purchases', ['company_id', 'status', 'created_at'], unique=False)
    op.create_table('purchase_deliveries',
    sa.Column('purchase_id', sa.UUID(), nullable=False),
    sa.Column('supplier_id', sa.UUID(), nullable=True),
    sa.Column('supplier_name', sa.String(length=120), nullable=True),
    sa.Column('received_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('received_by_name', sa.String(length=150), nullable=False),
    sa.Column('id', sa.UUID(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('company_id', sa.UUID(), nullable=False),
    sa.Column('created_by', sa.UUID(), nullable=False),
    sa.CheckConstraint('(supplier_id IS NULL) = (supplier_name IS NULL)', name=op.f('ck_purchase_deliveries_supplier_name')),
    sa.ForeignKeyConstraint(['company_id', 'purchase_id'], ['purchases.company_id', 'purchases.id'], name='fk_purchase_deliveries_purchase_purchases', ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['company_id', 'supplier_id'], ['suppliers.company_id', 'suppliers.id'], name='fk_purchase_deliveries_supplier_suppliers', ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['company_id'], ['companies.id'], name=op.f('fk_purchase_deliveries_company_id_companies'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['created_by'], ['users.id'], name=op.f('fk_purchase_deliveries_created_by_users'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_purchase_deliveries')),
    sa.UniqueConstraint('company_id', 'id', name='uq_purchase_deliveries_company_id')
    )
    op.create_index(op.f('ix_purchase_deliveries_company_id'), 'purchase_deliveries', ['company_id'], unique=False)
    op.create_index('ix_purchase_deliveries_company_purchase', 'purchase_deliveries', ['company_id', 'purchase_id'], unique=False)
    op.create_table('purchase_items',
    sa.Column('purchase_id', sa.UUID(), nullable=False),
    sa.Column('position', sa.Integer(), nullable=False),
    sa.Column('item_id', sa.UUID(), nullable=False),
    sa.Column('item_name', sa.String(length=120), nullable=False),
    sa.Column('item_sku', sa.String(length=40), nullable=True),
    sa.Column('unit', sa.String(length=2), nullable=False),
    sa.Column('base_unit', sa.String(length=2), nullable=False),
    sa.Column('quantity', sa.Numeric(precision=12, scale=3), nullable=False),
    sa.Column('input_unit', sa.String(length=2), nullable=True),
    sa.Column('package_id', sa.UUID(), nullable=True),
    sa.Column('package_name', sa.String(length=60), nullable=True),
    sa.Column('package_factor', sa.Numeric(precision=20, scale=4), nullable=True),
    sa.Column('quantity_base', sa.Numeric(precision=20, scale=4), nullable=False),
    sa.Column('supplier_id', sa.UUID(), nullable=True),
    sa.Column('supplier_name', sa.String(length=120), nullable=True),
    sa.Column('reference_price', sa.Numeric(precision=20, scale=8), nullable=True),
    sa.Column('reference_source', sa.String(length=20), nullable=True),
    sa.Column('estimated_total', sa.Numeric(precision=14, scale=2), nullable=True),
    sa.Column('status', sa.String(length=10), server_default=sa.text("'pending'"), nullable=False),
    sa.Column('missed_delivery_id', sa.UUID(), nullable=True),
    sa.Column('cancelled_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('cancelled_by', sa.UUID(), nullable=True),
    sa.Column('cancelled_by_name', sa.String(length=150), nullable=True),
    sa.Column('cancel_reason', sa.String(length=500), nullable=True),
    sa.Column('id', sa.UUID(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('company_id', sa.UUID(), nullable=False),
    sa.CheckConstraint("(status = 'cancelled') = (cancelled_at IS NOT NULL AND cancelled_by IS NOT NULL AND cancelled_by_name IS NOT NULL AND cancel_reason IS NOT NULL) AND (status = 'cancelled' OR cancelled_at IS NULL AND cancelled_by IS NULL AND cancelled_by_name IS NULL AND cancel_reason IS NULL)", name=op.f('ck_purchase_items_cancel_columns')),
    sa.CheckConstraint("missed_delivery_id IS NULL OR status = 'pending'", name=op.f('ck_purchase_items_missed_pending')),
    sa.CheckConstraint("reference_source IS NULL OR reference_source IN ('supplier', 'last_purchase')", name=op.f('ck_purchase_items_reference_source_valid')),
    sa.CheckConstraint("status IN ('pending', 'received', 'cancelled')", name=op.f('ck_purchase_items_status_valid')),
    sa.CheckConstraint('(input_unit IS NULL) <> (package_id IS NULL) AND (package_id IS NULL) = (package_name IS NULL) AND (package_id IS NULL) = (package_factor IS NULL)', name=op.f('ck_purchase_items_unit_or_package')),
    sa.CheckConstraint('(reference_price IS NULL) = (reference_source IS NULL) AND (reference_price IS NULL) = (estimated_total IS NULL)', name=op.f('ck_purchase_items_reference')),
    sa.CheckConstraint('(supplier_id IS NULL) = (supplier_name IS NULL)', name=op.f('ck_purchase_items_supplier_name')),
    sa.CheckConstraint('quantity > 0 AND quantity_base > 0', name=op.f('ck_purchase_items_quantity_positive')),
    sa.ForeignKeyConstraint(['cancelled_by'], ['users.id'], name=op.f('fk_purchase_items_cancelled_by_users'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['company_id', 'item_id'], ['inventory_items.company_id', 'inventory_items.id'], name='fk_purchase_items_item_inventory_items', ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['company_id', 'missed_delivery_id'], ['purchase_deliveries.company_id', 'purchase_deliveries.id'], name='fk_purchase_items_missed_delivery_purchase_deliveries', ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['company_id', 'purchase_id'], ['purchases.company_id', 'purchases.id'], name='fk_purchase_items_purchase_purchases', ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['company_id', 'supplier_id'], ['suppliers.company_id', 'suppliers.id'], name='fk_purchase_items_supplier_suppliers', ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['company_id'], ['companies.id'], name=op.f('fk_purchase_items_company_id_companies'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_purchase_items')),
    sa.UniqueConstraint('company_id', 'id', name='uq_purchase_items_company_id'),
    sa.UniqueConstraint('purchase_id', 'item_id', name='uq_purchase_items_purchase_item'),
    sa.UniqueConstraint('purchase_id', 'position', name='uq_purchase_items_purchase_position')
    )
    op.create_index(op.f('ix_purchase_items_company_id'), 'purchase_items', ['company_id'], unique=False)
    op.create_index('ix_purchase_items_company_item', 'purchase_items', ['company_id', 'item_id'], unique=False)
    op.create_table('purchase_receipts',
    sa.Column('purchase_id', sa.UUID(), nullable=False),
    sa.Column('purchase_item_id', sa.UUID(), nullable=False),
    sa.Column('delivery_id', sa.UUID(), nullable=False),
    sa.Column('movement_id', sa.UUID(), nullable=False),
    sa.Column('movement_code', sa.String(length=20), nullable=False),
    sa.Column('quantity', sa.Numeric(precision=12, scale=3), nullable=False),
    sa.Column('input_unit', sa.String(length=2), nullable=True),
    sa.Column('package_id', sa.UUID(), nullable=True),
    sa.Column('package_name', sa.String(length=60), nullable=True),
    sa.Column('package_factor', sa.Numeric(precision=20, scale=4), nullable=True),
    sa.Column('quantity_base', sa.Numeric(precision=20, scale=4), nullable=False),
    sa.Column('total_value', sa.Numeric(precision=14, scale=2), nullable=False),
    sa.Column('unit_cost', sa.Numeric(precision=20, scale=8), nullable=False),
    sa.Column('supplier_id', sa.UUID(), nullable=True),
    sa.Column('received_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('received_by_name', sa.String(length=150), nullable=False),
    sa.Column('status', sa.String(length=10), server_default=sa.text("'active'"), nullable=False),
    sa.Column('reversed_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('reversed_by', sa.UUID(), nullable=True),
    sa.Column('reversed_by_name', sa.String(length=150), nullable=True),
    sa.Column('reversal_reason', sa.String(length=500), nullable=True),
    sa.Column('reversal_movement_id', sa.UUID(), nullable=True),
    sa.Column('reversal_movement_code', sa.String(length=20), nullable=True),
    sa.Column('replaces_receipt_id', sa.UUID(), nullable=True),
    sa.Column('id', sa.UUID(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('company_id', sa.UUID(), nullable=False),
    sa.Column('created_by', sa.UUID(), nullable=False),
    sa.CheckConstraint("(status = 'reversed') = (reversed_at IS NOT NULL AND reversed_by IS NOT NULL AND reversed_by_name IS NOT NULL AND reversal_reason IS NOT NULL AND reversal_movement_id IS NOT NULL AND reversal_movement_code IS NOT NULL) AND (status = 'reversed' OR reversed_at IS NULL AND reversed_by IS NULL AND reversed_by_name IS NULL AND reversal_reason IS NULL AND reversal_movement_id IS NULL AND reversal_movement_code IS NULL)", name=op.f('ck_purchase_receipts_reversal_columns')),
    sa.CheckConstraint("status IN ('active', 'reversed')", name=op.f('ck_purchase_receipts_status_valid')),
    sa.CheckConstraint('(input_unit IS NULL) <> (package_id IS NULL) AND (package_id IS NULL) = (package_name IS NULL) AND (package_id IS NULL) = (package_factor IS NULL)', name=op.f('ck_purchase_receipts_unit_or_package')),
    sa.CheckConstraint('replaces_receipt_id IS NULL OR replaces_receipt_id <> id', name=op.f('ck_purchase_receipts_not_self')),
    sa.ForeignKeyConstraint(['company_id', 'delivery_id'], ['purchase_deliveries.company_id', 'purchase_deliveries.id'], name='fk_purchase_receipts_delivery_purchase_deliveries', ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['company_id', 'purchase_id'], ['purchases.company_id', 'purchases.id'], name='fk_purchase_receipts_purchase_purchases', ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['company_id', 'purchase_item_id'], ['purchase_items.company_id', 'purchase_items.id'], name='fk_purchase_receipts_purchase_item_purchase_items', ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['company_id', 'supplier_id'], ['suppliers.company_id', 'suppliers.id'], name='fk_purchase_receipts_supplier_suppliers', ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['company_id'], ['companies.id'], name=op.f('fk_purchase_receipts_company_id_companies'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['created_by'], ['users.id'], name=op.f('fk_purchase_receipts_created_by_users'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['movement_id'], ['stock_movements.id'], name=op.f('fk_purchase_receipts_movement_id_stock_movements'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['replaces_receipt_id'], ['purchase_receipts.id'], name=op.f('fk_purchase_receipts_replaces_receipt_id_purchase_receipts'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['reversal_movement_id'], ['stock_movements.id'], name=op.f('fk_purchase_receipts_reversal_movement_id_stock_movements'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['reversed_by'], ['users.id'], name=op.f('fk_purchase_receipts_reversed_by_users'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_purchase_receipts')),
    sa.UniqueConstraint('movement_id', name='uq_purchase_receipts_movement_id'),
    sa.UniqueConstraint('replaces_receipt_id', name='uq_purchase_receipts_replaces_receipt_id')
    )
    op.create_index('ix_purchase_receipts_company_delivery', 'purchase_receipts', ['company_id', 'delivery_id'], unique=False)
    op.create_index(op.f('ix_purchase_receipts_company_id'), 'purchase_receipts', ['company_id'], unique=False)
    op.create_index('ix_purchase_receipts_company_purchase', 'purchase_receipts', ['company_id', 'purchase_id'], unique=False)
    op.create_index('uq_purchase_receipts_active_item', 'purchase_receipts', ['purchase_item_id'], unique=True, postgresql_where=sa.text("status = 'active'"))


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_index('uq_purchase_receipts_active_item', table_name='purchase_receipts', postgresql_where=sa.text("status = 'active'"))
    op.drop_index('ix_purchase_receipts_company_purchase', table_name='purchase_receipts')
    op.drop_index(op.f('ix_purchase_receipts_company_id'), table_name='purchase_receipts')
    op.drop_index('ix_purchase_receipts_company_delivery', table_name='purchase_receipts')
    op.drop_table('purchase_receipts')
    op.drop_index('ix_purchase_items_company_item', table_name='purchase_items')
    op.drop_index(op.f('ix_purchase_items_company_id'), table_name='purchase_items')
    op.drop_table('purchase_items')
    op.drop_index('ix_purchase_deliveries_company_purchase', table_name='purchase_deliveries')
    op.drop_index(op.f('ix_purchase_deliveries_company_id'), table_name='purchase_deliveries')
    op.drop_table('purchase_deliveries')
    op.drop_index('ix_purchases_company_status_created', table_name='purchases')
    op.drop_index(op.f('ix_purchases_company_id'), table_name='purchases')
    op.drop_index('ix_purchases_company_created', table_name='purchases')
    op.drop_table('purchases')
    op.drop_table('purchase_counters')
