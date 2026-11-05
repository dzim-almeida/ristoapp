"""inventory: create lots and allocations (Inventory 17; production decisions 43 to 51)

Lots of semi-prepared items with their own balance, their portions (labels) and the
allocation of each ledger line to the lots it touched (lot_id null = "Sem lote").
Allocations are append-only like the ledger. Existing balances become "Sem lote"
(decision 48): no data is created. The ledger's lot_id gains its foreign key.

Revision ID: 3ce6e0259042
Revises: a136dc1daafd
Create Date: 2026-11-05 18:09:39.498472

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '3ce6e0259042'
down_revision: Union[str, Sequence[str], None] = 'a136dc1daafd'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

ALLOCATIONS_DELETE_GUARD_FUNCTION = """
CREATE FUNCTION stock_lot_allocations_guard_delete() RETURNS trigger
LANGUAGE plpgsql AS $$
BEGIN
  -- Only the cascade from deleting the item (through its ledger lines or its lots) gets here
  -- with the item already gone. Any other DELETE is refused.
  IF EXISTS (
    SELECT 1 FROM stock_movements m JOIN inventory_items i ON i.id = m.item_id WHERE m.id = OLD.movement_id
  ) THEN
    RAISE EXCEPTION 'DELETE on stock_lot_allocations is not allowed: append-only table';
  END IF;
  RETURN OLD;
END
$$;
"""


def upgrade() -> None:
    op.create_table('stock_lots',
    sa.Column('item_id', sa.UUID(), nullable=False),
    sa.Column('code', sa.String(length=30), nullable=False),
    sa.Column('origin', sa.String(length=20), nullable=False),
    sa.Column('reference_id', sa.UUID(), nullable=False),
    sa.Column('conservation_mode_id', sa.UUID(), nullable=False),
    sa.Column('conservation_mode_name', sa.String(length=40), nullable=False),
    sa.Column('temperature_range', sa.String(length=40), nullable=False),
    sa.Column('shelf_life_hours', sa.Integer(), nullable=False),
    sa.Column('produced_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('expires_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('limited_by_lot_id', sa.UUID(), nullable=True),
    sa.Column('origin_unlotted', sa.Boolean(), nullable=False),
    sa.Column('initial_quantity', sa.Numeric(precision=20, scale=4), nullable=False),
    sa.Column('balance', sa.Numeric(precision=20, scale=4), nullable=False),
    sa.Column('portioning', sa.String(length=10), nullable=False),
    sa.Column('portion_quantity', sa.Numeric(precision=20, scale=4), nullable=True),
    sa.Column('portion_count', sa.Integer(), nullable=True),
    sa.Column('remainder_quantity', sa.Numeric(precision=20, scale=4), nullable=True),
    sa.Column('created_by_name', sa.String(length=150), nullable=False),
    sa.Column('id', sa.UUID(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('company_id', sa.UUID(), nullable=False),
    sa.Column('created_by', sa.UUID(), nullable=False),
    sa.CheckConstraint("origin IN ('production')", name=op.f('ck_stock_lots_origin_valid')),
    sa.CheckConstraint("portioning IN ('whole', 'portions')", name=op.f('ck_stock_lots_portioning_valid')),
    sa.CheckConstraint('balance >= 0', name=op.f('ck_stock_lots_balance_not_negative')),
    sa.CheckConstraint('expires_at > produced_at', name=op.f('ck_stock_lots_expiry_after_production')),
    sa.CheckConstraint('initial_quantity > 0', name=op.f('ck_stock_lots_initial_positive')),
    sa.ForeignKeyConstraint(['company_id'], ['companies.id'], name=op.f('fk_stock_lots_company_id_companies'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['conservation_mode_id'], ['conservation_modes.id'], name=op.f('fk_stock_lots_conservation_mode_id_conservation_modes'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['created_by'], ['users.id'], name=op.f('fk_stock_lots_created_by_users'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['item_id'], ['inventory_items.id'], name=op.f('fk_stock_lots_item_id_inventory_items'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['limited_by_lot_id'], ['stock_lots.id'], name=op.f('fk_stock_lots_limited_by_lot_id_stock_lots'), ondelete='SET NULL'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_stock_lots')),
    sa.UniqueConstraint('company_id', 'code', name='uq_stock_lots_company_code'),
    sa.UniqueConstraint('company_id', 'reference_id', name='uq_stock_lots_company_reference')
    )
    op.create_index('ix_stock_lots_company_expires', 'stock_lots', ['company_id', 'expires_at'], unique=False)
    op.create_index(op.f('ix_stock_lots_company_id'), 'stock_lots', ['company_id'], unique=False)
    op.create_index('ix_stock_lots_pvps', 'stock_lots', ['company_id', 'item_id', 'expires_at'], unique=False, postgresql_where=sa.text('balance > 0'))
    op.create_table('stock_lot_portions',
    sa.Column('lot_id', sa.UUID(), nullable=False),
    sa.Column('number', sa.Integer(), nullable=False),
    sa.Column('kind', sa.String(length=10), nullable=False),
    sa.Column('quantity', sa.Numeric(precision=20, scale=4), nullable=False),
    sa.Column('status', sa.String(length=15), server_default=sa.text("'stored'"), nullable=False),
    sa.Column('parent_id', sa.UUID(), nullable=True),
    sa.Column('id', sa.UUID(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('company_id', sa.UUID(), nullable=False),
    sa.CheckConstraint("kind IN ('whole', 'portion', 'remainder', 'leftover')", name=op.f('ck_stock_lot_portions_kind_valid')),
    sa.CheckConstraint("status IN ('stored', 'separated', 'used', 'replaced', 'label_pending')", name=op.f('ck_stock_lot_portions_status_valid')),
    sa.CheckConstraint('quantity > 0', name=op.f('ck_stock_lot_portions_quantity_positive')),
    sa.ForeignKeyConstraint(['company_id'], ['companies.id'], name=op.f('fk_stock_lot_portions_company_id_companies'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['lot_id'], ['stock_lots.id'], name=op.f('fk_stock_lot_portions_lot_id_stock_lots'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['parent_id'], ['stock_lot_portions.id'], name=op.f('fk_stock_lot_portions_parent_id_stock_lot_portions')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_stock_lot_portions')),
    sa.UniqueConstraint('lot_id', 'number', name='uq_stock_lot_portions_number')
    )
    op.create_index(op.f('ix_stock_lot_portions_company_id'), 'stock_lot_portions', ['company_id'], unique=False)
    op.create_index(op.f('ix_stock_lot_portions_lot_id'), 'stock_lot_portions', ['lot_id'], unique=False)
    op.create_table('stock_lot_allocations',
    sa.Column('movement_id', sa.UUID(), nullable=False),
    sa.Column('lot_id', sa.UUID(), nullable=True),
    sa.Column('quantity', sa.Numeric(precision=20, scale=4), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('id', sa.UUID(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('company_id', sa.UUID(), nullable=False),
    sa.CheckConstraint('quantity <> 0', name=op.f('ck_stock_lot_allocations_quantity_not_zero')),
    sa.ForeignKeyConstraint(['company_id'], ['companies.id'], name=op.f('fk_stock_lot_allocations_company_id_companies'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['lot_id'], ['stock_lots.id'], name=op.f('fk_stock_lot_allocations_lot_id_stock_lots'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['movement_id'], ['stock_movements.id'], name=op.f('fk_stock_lot_allocations_movement_id_stock_movements'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_stock_lot_allocations'))
    )
    op.create_index(op.f('ix_stock_lot_allocations_company_id'), 'stock_lot_allocations', ['company_id'], unique=False)
    op.create_index('ix_stock_lot_allocations_lot', 'stock_lot_allocations', ['lot_id', 'created_at'], unique=False, postgresql_where=sa.text('lot_id IS NOT NULL'))
    op.create_index('ix_stock_lot_allocations_movement', 'stock_lot_allocations', ['movement_id'], unique=False)
    op.create_foreign_key(op.f('fk_stock_movements_lot_id_stock_lots'), 'stock_movements', 'stock_lots', ['lot_id'], ['id'])

    # Append-only, as the ledger (decision 50): no UPDATE, no TRUNCATE, DELETE only when the
    # item is gone (the cascade of a newly created item, as stock_movements_guard_delete)
    op.execute(ALLOCATIONS_DELETE_GUARD_FUNCTION)
    op.execute(
        "CREATE TRIGGER stock_lot_allocations_no_update BEFORE UPDATE ON stock_lot_allocations "
        "FOR EACH ROW EXECUTE FUNCTION inventory_block_mutation()"
    )
    op.execute(
        "CREATE TRIGGER stock_lot_allocations_no_truncate BEFORE TRUNCATE ON stock_lot_allocations "
        "FOR EACH STATEMENT EXECUTE FUNCTION inventory_block_mutation()"
    )
    op.execute(
        "CREATE TRIGGER stock_lot_allocations_delete_only_by_item_cascade BEFORE DELETE ON stock_lot_allocations "
        "FOR EACH ROW EXECUTE FUNCTION stock_lot_allocations_guard_delete()"
    )


def downgrade() -> None:
    # Production history: never dropped with data (as Transactions 11 D7)
    op.execute(
        "DO $$ BEGIN IF EXISTS (SELECT 1 FROM stock_lots) OR EXISTS (SELECT 1 FROM stock_lot_allocations) "
        "THEN RAISE EXCEPTION 'lots or allocations exist; refusing to downgrade'; END IF; END $$"
    )
    op.execute("DROP TRIGGER stock_lot_allocations_delete_only_by_item_cascade ON stock_lot_allocations")
    op.execute("DROP TRIGGER stock_lot_allocations_no_truncate ON stock_lot_allocations")
    op.execute("DROP TRIGGER stock_lot_allocations_no_update ON stock_lot_allocations")
    op.execute("DROP FUNCTION stock_lot_allocations_guard_delete()")
    op.drop_constraint(op.f('fk_stock_movements_lot_id_stock_lots'), 'stock_movements', type_='foreignkey')
    op.drop_index('ix_stock_lot_allocations_movement', table_name='stock_lot_allocations')
    op.drop_index('ix_stock_lot_allocations_lot', table_name='stock_lot_allocations', postgresql_where=sa.text('lot_id IS NOT NULL'))
    op.drop_index(op.f('ix_stock_lot_allocations_company_id'), table_name='stock_lot_allocations')
    op.drop_table('stock_lot_allocations')
    op.drop_index(op.f('ix_stock_lot_portions_lot_id'), table_name='stock_lot_portions')
    op.drop_index(op.f('ix_stock_lot_portions_company_id'), table_name='stock_lot_portions')
    op.drop_table('stock_lot_portions')
    op.drop_index('ix_stock_lots_pvps', table_name='stock_lots', postgresql_where=sa.text('balance > 0'))
    op.drop_index(op.f('ix_stock_lots_company_id'), table_name='stock_lots')
    op.drop_index('ix_stock_lots_company_expires', table_name='stock_lots')
    op.drop_table('stock_lots')
