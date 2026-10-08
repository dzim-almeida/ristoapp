"""inventory: create items, packages and stock movements

Revision ID: 405ad29d39af
Revises: 1a52fb0fd55f
Create Date: 2026-10-07 21:41:32.242496

Items, packages and the stock ledger of the inventory module (Inventory 02). The pg_trgm
extension, the ledger guard function and the triggers are written by hand.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '405ad29d39af'
down_revision: Union[str, Sequence[str], None] = '1a52fb0fd55f'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

LEDGER_DELETE_GUARD_FUNCTION = """
CREATE FUNCTION stock_movements_guard_delete() RETURNS trigger
LANGUAGE plpgsql AS $$
BEGIN
  -- Only the cascade from deleting the item reaches here with the item already gone
  -- (newly created item, plan §7). Any other DELETE is refused.
  IF EXISTS (SELECT 1 FROM inventory_items WHERE id = OLD.item_id) THEN
    RAISE EXCEPTION 'DELETE on stock_movements is not allowed: append-only table';
  END IF;
  RETURN OLD;
END
$$;
"""


def upgrade() -> None:
    """Upgrade schema."""
    # Similar names (decision 14)
    op.execute("CREATE EXTENSION IF NOT EXISTS pg_trgm")
    op.create_table('inventory_items',
    sa.Column('category_id', sa.UUID(), nullable=False),
    sa.Column('name', sa.String(length=120), nullable=False),
    sa.Column('normalized_name', sa.String(length=120), nullable=False),
    sa.Column('sku', sa.String(length=40), nullable=True),
    sa.Column('normalized_sku', sa.String(length=40), nullable=True),
    sa.Column('description', sa.Text(), nullable=True),
    sa.Column('base_unit', sa.String(length=2), nullable=False),
    sa.Column('unit', sa.String(length=2), nullable=False),
    sa.Column('valuation_method', sa.String(length=20), nullable=False),
    sa.Column('min_stock', sa.Numeric(precision=14, scale=4), nullable=False),
    sa.Column('max_stock', sa.Numeric(precision=14, scale=4), nullable=False),
    sa.Column('is_active', sa.Boolean(), server_default=sa.text('true'), nullable=False),
    sa.Column('id', sa.UUID(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('company_id', sa.UUID(), nullable=False),
    sa.Column('created_by', sa.UUID(), nullable=False),
    sa.CheckConstraint("(base_unit = 'g' AND unit IN ('kg', 'g')) OR (base_unit = 'ml' AND unit IN ('l', 'ml')) OR (base_unit = 'un' AND unit = 'un')", name=op.f('ck_inventory_items_unit_matches_base')),
    sa.CheckConstraint("base_unit IN ('g', 'ml', 'un')", name=op.f('ck_inventory_items_base_unit_valid')),
    sa.CheckConstraint("name <> ''", name=op.f('ck_inventory_items_name_not_blank')),
    sa.CheckConstraint("valuation_method IN ('moving_average', 'last_purchase')", name=op.f('ck_inventory_items_valuation_method_valid')),
    sa.CheckConstraint('max_stock > min_stock', name=op.f('ck_inventory_items_max_stock_above_min')),
    sa.CheckConstraint('min_stock >= 0', name=op.f('ck_inventory_items_min_stock_not_negative')),
    sa.ForeignKeyConstraint(['category_id'], ['inventory_categories.id'], name=op.f('fk_inventory_items_category_id_inventory_categories'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['company_id'], ['companies.id'], name=op.f('fk_inventory_items_company_id_companies'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['created_by'], ['users.id'], name=op.f('fk_inventory_items_created_by_users'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_inventory_items')),
    sa.UniqueConstraint('company_id', 'normalized_name', name='uq_inventory_items_company_normalized_name'),
    sa.UniqueConstraint('company_id', 'normalized_sku', name='uq_inventory_items_company_normalized_sku')
    )
    op.create_index(op.f('ix_inventory_items_category_id'), 'inventory_items', ['category_id'], unique=False)
    op.create_index(op.f('ix_inventory_items_company_id'), 'inventory_items', ['company_id'], unique=False)
    op.create_table('inventory_item_packages',
    sa.Column('item_id', sa.UUID(), nullable=False),
    sa.Column('name', sa.String(length=60), nullable=False),
    sa.Column('normalized_name', sa.String(length=60), nullable=False),
    sa.Column('factor', sa.Numeric(precision=14, scale=4), nullable=False),
    sa.Column('is_active', sa.Boolean(), server_default=sa.text('true'), nullable=False),
    sa.Column('id', sa.UUID(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('company_id', sa.UUID(), nullable=False),
    sa.Column('created_by', sa.UUID(), nullable=False),
    sa.CheckConstraint('factor > 0', name=op.f('ck_inventory_item_packages_factor_positive')),
    sa.ForeignKeyConstraint(['company_id'], ['companies.id'], name=op.f('fk_inventory_item_packages_company_id_companies'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['created_by'], ['users.id'], name=op.f('fk_inventory_item_packages_created_by_users'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['item_id'], ['inventory_items.id'], name=op.f('fk_inventory_item_packages_item_id_inventory_items'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_inventory_item_packages')),
    sa.UniqueConstraint('item_id', 'normalized_name', name='uq_inventory_item_packages_item_normalized_name')
    )
    op.create_index(op.f('ix_inventory_item_packages_company_id'), 'inventory_item_packages', ['company_id'], unique=False)
    op.create_index(op.f('ix_inventory_item_packages_item_id'), 'inventory_item_packages', ['item_id'], unique=False)
    op.create_table('stock_movements',
    sa.Column('entry_number', sa.BigInteger(), sa.Identity(always=True), nullable=False),
    sa.Column('item_id', sa.UUID(), nullable=False),
    sa.Column('movement_type', sa.String(length=30), nullable=False),
    sa.Column('reversal_of_id', sa.UUID(), nullable=True),
    sa.Column('input_quantity', sa.Numeric(precision=14, scale=3), nullable=False),
    sa.Column('input_unit', sa.String(length=2), nullable=True),
    sa.Column('package_id', sa.UUID(), nullable=True),
    sa.Column('applied_factor', sa.Numeric(precision=14, scale=4), nullable=False),
    sa.Column('quantity', sa.Numeric(precision=20, scale=4), nullable=False),
    sa.Column('total_value', sa.Numeric(precision=14, scale=2), nullable=True),
    sa.Column('unit_cost', sa.Numeric(precision=20, scale=8), nullable=True),
    sa.Column('average_cost_after', sa.Numeric(precision=20, scale=8), nullable=True),
    sa.Column('lot_id', sa.UUID(), nullable=True),
    sa.Column('device_id', sa.String(length=100), nullable=True),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('id', sa.UUID(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('company_id', sa.UUID(), nullable=False),
    sa.Column('created_by', sa.UUID(), nullable=False),
    sa.CheckConstraint("input_unit IS NULL OR input_unit IN ('kg', 'g', 'l', 'ml', 'un')", name=op.f('ck_stock_movements_input_unit_valid')),
    sa.CheckConstraint("movement_type IN ('initial_balance', 'reversal', 'purchase', 'production_use', 'waste', 'stock_adjustment')", name=op.f('ck_stock_movements_movement_type_valid')),
    sa.CheckConstraint('(input_unit IS NULL) <> (package_id IS NULL)', name=op.f('ck_stock_movements_unit_or_package')),
    sa.CheckConstraint('applied_factor > 0', name=op.f('ck_stock_movements_applied_factor_positive')),
    sa.CheckConstraint('quantity <> 0', name=op.f('ck_stock_movements_quantity_not_zero')),
    sa.ForeignKeyConstraint(['company_id'], ['companies.id'], name=op.f('fk_stock_movements_company_id_companies'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['created_by'], ['users.id'], name=op.f('fk_stock_movements_created_by_users'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['item_id'], ['inventory_items.id'], name=op.f('fk_stock_movements_item_id_inventory_items'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['package_id'], ['inventory_item_packages.id'], name=op.f('fk_stock_movements_package_id_inventory_item_packages')),
    sa.ForeignKeyConstraint(['reversal_of_id'], ['stock_movements.id'], name=op.f('fk_stock_movements_reversal_of_id_stock_movements')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_stock_movements')),
    sa.UniqueConstraint('entry_number', name=op.f('uq_stock_movements_entry_number'))
    )
    op.create_index(op.f('ix_stock_movements_company_id'), 'stock_movements', ['company_id'], unique=False)
    op.create_index('ix_stock_movements_item_entry', 'stock_movements', ['item_id', 'entry_number'], unique=False)

    # Append-only ledger (decision 3); inventory_block_mutation() comes from Inventory 01
    op.execute(LEDGER_DELETE_GUARD_FUNCTION)
    op.execute(
        "CREATE TRIGGER stock_movements_no_update BEFORE UPDATE ON stock_movements "
        "FOR EACH ROW EXECUTE FUNCTION inventory_block_mutation()"
    )
    op.execute(
        "CREATE TRIGGER stock_movements_no_truncate BEFORE TRUNCATE ON stock_movements "
        "FOR EACH STATEMENT EXECUTE FUNCTION inventory_block_mutation()"
    )
    op.execute(
        "CREATE TRIGGER stock_movements_delete_only_by_item_cascade BEFORE DELETE ON stock_movements "
        "FOR EACH ROW EXECUTE FUNCTION stock_movements_guard_delete()"
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.execute("DROP TRIGGER stock_movements_delete_only_by_item_cascade ON stock_movements")
    op.execute("DROP TRIGGER stock_movements_no_truncate ON stock_movements")
    op.execute("DROP TRIGGER stock_movements_no_update ON stock_movements")
    op.execute("DROP FUNCTION stock_movements_guard_delete()")
    op.drop_index('ix_stock_movements_item_entry', table_name='stock_movements')
    op.drop_index(op.f('ix_stock_movements_company_id'), table_name='stock_movements')
    op.drop_table('stock_movements')
    op.drop_index(op.f('ix_inventory_item_packages_item_id'), table_name='inventory_item_packages')
    op.drop_index(op.f('ix_inventory_item_packages_company_id'), table_name='inventory_item_packages')
    op.drop_table('inventory_item_packages')
    op.drop_index(op.f('ix_inventory_items_company_id'), table_name='inventory_items')
    op.drop_index(op.f('ix_inventory_items_category_id'), table_name='inventory_items')
    op.drop_table('inventory_items')
    op.execute("DROP EXTENSION IF EXISTS pg_trgm")
