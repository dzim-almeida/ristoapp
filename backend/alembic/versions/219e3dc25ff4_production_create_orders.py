"""production: create orders (Production 01 §6.4)

Production orders with the columns of the three statuses, their items and the code counter
per company and year.

Revision ID: 219e3dc25ff4
Revises: b5841d7828da
Create Date: 2026-10-29 20:39:47.843949

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '219e3dc25ff4'
down_revision: Union[str, Sequence[str], None] = 'b5841d7828da'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table('production_order_counters',
    sa.Column('company_id', sa.UUID(), nullable=False),
    sa.Column('year', sa.Integer(), nullable=False),
    sa.Column('last_number', sa.Integer(), nullable=False),
    sa.ForeignKeyConstraint(['company_id'], ['companies.id'], name=op.f('fk_production_order_counters_company_id_companies'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('company_id', 'year', name=op.f('pk_production_order_counters'))
    )
    op.create_table('production_orders',
    sa.Column('code_year', sa.Integer(), nullable=False),
    sa.Column('code_number', sa.Integer(), nullable=False),
    sa.Column('created_by_name', sa.String(length=150), nullable=False),
    sa.Column('recipe_id', sa.UUID(), nullable=False),
    sa.Column('recipe_code', sa.String(length=20), nullable=False),
    sa.Column('recipe_name', sa.String(length=120), nullable=False),
    sa.Column('recipe_normalized_name', sa.String(length=120), nullable=False),
    sa.Column('category_name', sa.String(length=80), nullable=False),
    sa.Column('output_item_id', sa.UUID(), nullable=False),
    sa.Column('unit', sa.String(length=2), nullable=False),
    sa.Column('recipe_yield_quantity', sa.Numeric(precision=14, scale=3), nullable=False),
    sa.Column('recipe_yield_base', sa.Numeric(precision=20, scale=4), nullable=False),
    sa.Column('planned_quantity', sa.Numeric(precision=14, scale=3), nullable=False),
    sa.Column('planned_base', sa.Numeric(precision=20, scale=4), nullable=False),
    sa.Column('status', sa.String(length=10), server_default=sa.text("'pending'"), nullable=False),
    sa.Column('actual_quantity', sa.Numeric(precision=14, scale=3), nullable=True),
    sa.Column('actual_base', sa.Numeric(precision=20, scale=4), nullable=True),
    sa.Column('yield_variance_percent', sa.Numeric(precision=9, scale=2), nullable=True),
    sa.Column('real_cost', sa.Numeric(precision=14, scale=2), nullable=True),
    sa.Column('real_unit_cost_base', sa.Numeric(precision=20, scale=8), nullable=True),
    sa.Column('theoretical_cost', sa.Numeric(precision=14, scale=2), nullable=True),
    sa.Column('theoretical_unit_cost_base', sa.Numeric(precision=20, scale=8), nullable=True),
    sa.Column('theoretical_missing_cost', sa.Boolean(), nullable=True),
    sa.Column('cancel_kind', sa.String(length=10), nullable=True),
    sa.Column('loss_category', sa.String(length=20), nullable=True),
    sa.Column('justification', sa.String(length=400), nullable=True),
    sa.Column('loss_cost', sa.Numeric(precision=14, scale=2), nullable=True),
    sa.Column('closed_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('closed_by', sa.UUID(), nullable=True),
    sa.Column('closed_by_name', sa.String(length=150), nullable=True),
    sa.Column('id', sa.UUID(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('company_id', sa.UUID(), nullable=False),
    sa.Column('created_by', sa.UUID(), nullable=False),
    sa.CheckConstraint("(cancel_kind = 'loss' AND loss_category IS NOT NULL AND loss_cost IS NOT NULL) OR (cancel_kind IS DISTINCT FROM 'loss' AND loss_category IS NULL AND loss_cost IS NULL)", name=op.f('ck_production_orders_loss_columns_consistent')),
    sa.CheckConstraint("(status = 'pending' AND closed_at IS NULL AND actual_base IS NULL AND cancel_kind IS NULL) OR (status = 'completed' AND closed_at IS NOT NULL AND actual_base > 0 AND real_cost IS NOT NULL AND cancel_kind IS NULL) OR (status = 'cancelled' AND closed_at IS NOT NULL AND actual_base IS NULL AND cancel_kind IS NOT NULL AND justification IS NOT NULL)", name=op.f('ck_production_orders_status_columns_consistent')),
    sa.CheckConstraint("cancel_kind IS NULL OR cancel_kind IN ('unused', 'loss')", name=op.f('ck_production_orders_cancel_kind_valid')),
    sa.CheckConstraint("loss_category IS NULL OR loss_category IN ('burn', 'contamination', 'weighing_error', 'other')", name=op.f('ck_production_orders_loss_category_valid')),
    sa.CheckConstraint("status IN ('pending', 'completed', 'cancelled')", name=op.f('ck_production_orders_status_valid')),
    sa.CheckConstraint("unit IN ('kg', 'l', 'un')", name=op.f('ck_production_orders_unit_valid')),
    sa.CheckConstraint('planned_quantity > 0 AND planned_base > 0', name=op.f('ck_production_orders_planned_positive')),
    sa.CheckConstraint('recipe_yield_quantity > 0 AND recipe_yield_base > 0', name=op.f('ck_production_orders_recipe_yield_positive')),
    sa.ForeignKeyConstraint(['closed_by'], ['users.id'], name=op.f('fk_production_orders_closed_by_users'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['company_id'], ['companies.id'], name=op.f('fk_production_orders_company_id_companies'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['created_by'], ['users.id'], name=op.f('fk_production_orders_created_by_users'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['output_item_id'], ['inventory_items.id'], name=op.f('fk_production_orders_output_item_id_inventory_items'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['recipe_id'], ['recipes.id'], name=op.f('fk_production_orders_recipe_id_recipes'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_production_orders')),
    sa.UniqueConstraint('company_id', 'code_year', 'code_number', name='uq_production_orders_company_code')
    )
    op.create_index('ix_production_orders_company_closed', 'production_orders', ['company_id', 'closed_at'], unique=False)
    op.create_index(op.f('ix_production_orders_company_id'), 'production_orders', ['company_id'], unique=False)
    op.create_index('ix_production_orders_company_status_created', 'production_orders', ['company_id', 'status', 'created_at'], unique=False)
    op.create_table('production_order_items',
    sa.Column('order_id', sa.UUID(), nullable=False),
    sa.Column('item_id', sa.UUID(), nullable=False),
    sa.Column('position', sa.Integer(), nullable=False),
    sa.Column('required_base', sa.Numeric(precision=20, scale=4), nullable=False),
    sa.Column('posted_total_value', sa.Numeric(precision=14, scale=2), nullable=True),
    sa.Column('posted_unit_cost', sa.Numeric(precision=20, scale=8), nullable=True),
    sa.Column('id', sa.UUID(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('company_id', sa.UUID(), nullable=False),
    sa.CheckConstraint('required_base > 0', name=op.f('ck_production_order_items_required_positive')),
    sa.ForeignKeyConstraint(['company_id'], ['companies.id'], name=op.f('fk_production_order_items_company_id_companies'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['item_id'], ['inventory_items.id'], name=op.f('fk_production_order_items_item_id_inventory_items'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['order_id'], ['production_orders.id'], name=op.f('fk_production_order_items_order_id_production_orders'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_production_order_items')),
    sa.UniqueConstraint('order_id', 'item_id', name='uq_production_order_items_order_item')
    )
    op.create_index(op.f('ix_production_order_items_company_id'), 'production_order_items', ['company_id'], unique=False)
    op.create_index(op.f('ix_production_order_items_order_id'), 'production_order_items', ['order_id'], unique=False)


def downgrade() -> None:
    op.drop_index(op.f('ix_production_order_items_order_id'), table_name='production_order_items')
    op.drop_index(op.f('ix_production_order_items_company_id'), table_name='production_order_items')
    op.drop_table('production_order_items')
    op.drop_index('ix_production_orders_company_status_created', table_name='production_orders')
    op.drop_index(op.f('ix_production_orders_company_id'), table_name='production_orders')
    op.drop_index('ix_production_orders_company_closed', table_name='production_orders')
    op.drop_table('production_orders')
    op.drop_table('production_order_counters')
