"""production: add order shelf lives and lot (Production 07; production decisions 43, 46, 55 and 57)

Shelf lives copied by each order and, on the completed ones, the mode chosen, the portioning
and the lot. Orders completed before keep no lot (decision 48, D3).

Revision ID: 1c57deeacbe3
Revises: 67bb664ff881
Create Date: 2026-11-05 18:36:59.964672

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '1c57deeacbe3'
down_revision: Union[str, Sequence[str], None] = '67bb664ff881'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table('production_order_shelf_lives',
    sa.Column('order_id', sa.UUID(), nullable=False),
    sa.Column('position', sa.Integer(), nullable=False),
    sa.Column('conservation_mode_id', sa.UUID(), nullable=False),
    sa.Column('conservation_mode_name', sa.String(length=40), nullable=False),
    sa.Column('temperature_range', sa.String(length=40), nullable=False),
    sa.Column('shelf_life_hours', sa.Integer(), nullable=False),
    sa.Column('copied_at_completion', sa.Boolean(), server_default=sa.text('false'), nullable=False),
    sa.Column('id', sa.UUID(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('company_id', sa.UUID(), nullable=False),
    sa.CheckConstraint('shelf_life_hours >= 1', name=op.f('ck_production_order_shelf_lives_hours_positive')),
    sa.ForeignKeyConstraint(['company_id'], ['companies.id'], name=op.f('fk_production_order_shelf_lives_company_id_companies'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['conservation_mode_id'], ['conservation_modes.id'], name=op.f('fk_production_order_shelf_lives_conservation_mode_id_conservation_modes'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['order_id'], ['production_orders.id'], name=op.f('fk_production_order_shelf_lives_order_id_production_orders'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_production_order_shelf_lives')),
    sa.UniqueConstraint('order_id', 'position', name='uq_order_shelf_lives_position')
    )
    op.create_index(op.f('ix_production_order_shelf_lives_company_id'), 'production_order_shelf_lives', ['company_id'], unique=False)
    op.create_index(op.f('ix_production_order_shelf_lives_order_id'), 'production_order_shelf_lives', ['order_id'], unique=False)
    op.add_column('production_orders', sa.Column('conservation_mode_id', sa.UUID(), nullable=True))
    op.add_column('production_orders', sa.Column('portioning', sa.String(length=10), nullable=True))
    op.add_column('production_orders', sa.Column('portion_quantity_base', sa.Numeric(precision=20, scale=4), nullable=True))
    op.add_column('production_orders', sa.Column('portion_count', sa.Integer(), nullable=True))
    op.add_column('production_orders', sa.Column('lot_id', sa.UUID(), nullable=True))
    op.create_foreign_key(op.f('fk_production_orders_lot_id_stock_lots'), 'production_orders', 'stock_lots', ['lot_id'], ['id'])
    op.create_foreign_key(op.f('fk_production_orders_conservation_mode_id_conservation_modes'), 'production_orders', 'conservation_modes', ['conservation_mode_id'], ['id'], ondelete='RESTRICT')
    op.create_check_constraint('lot_with_portioning', 'production_orders', '(portioning IS NULL) = (lot_id IS NULL)')
    op.create_check_constraint('lot_only_completed', 'production_orders', "portioning IS NULL OR status = 'completed'")
    op.create_check_constraint('portioning_valid', 'production_orders', "portioning IS NULL OR portioning IN ('whole', 'portions')")


def downgrade() -> None:
    op.execute(
        "DO $$ BEGIN IF EXISTS (SELECT 1 FROM production_orders WHERE lot_id IS NOT NULL) "
        "OR EXISTS (SELECT 1 FROM production_order_shelf_lives) "
        "THEN RAISE EXCEPTION 'orders with shelf lives or lots exist; refusing to downgrade'; END IF; END $$"
    )
    op.drop_constraint(op.f('ck_production_orders_portioning_valid'), 'production_orders', type_='check')
    op.drop_constraint(op.f('ck_production_orders_lot_only_completed'), 'production_orders', type_='check')
    op.drop_constraint(op.f('ck_production_orders_lot_with_portioning'), 'production_orders', type_='check')
    op.drop_constraint(op.f('fk_production_orders_conservation_mode_id_conservation_modes'), 'production_orders', type_='foreignkey')
    op.drop_constraint(op.f('fk_production_orders_lot_id_stock_lots'), 'production_orders', type_='foreignkey')
    op.drop_column('production_orders', 'lot_id')
    op.drop_column('production_orders', 'portion_count')
    op.drop_column('production_orders', 'portion_quantity_base')
    op.drop_column('production_orders', 'portioning')
    op.drop_column('production_orders', 'conservation_mode_id')
    op.drop_index(op.f('ix_production_order_shelf_lives_order_id'), table_name='production_order_shelf_lives')
    op.drop_index(op.f('ix_production_order_shelf_lives_company_id'), table_name='production_order_shelf_lives')
    op.drop_table('production_order_shelf_lives')
