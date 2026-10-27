"""recipes: create recipes and composition (Tech-spec 02 §6.2)

No cost column: every cost is computed on read (tech-spec decision 2).

Revision ID: 10a128b0c920
Revises: 16af38b96385
Create Date: 2026-10-22 19:44:34.993416

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '10a128b0c920'
down_revision: Union[str, Sequence[str], None] = '16af38b96385'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table('recipe_code_counters',
    sa.Column('company_id', sa.UUID(), nullable=False),
    sa.Column('last_number', sa.Integer(), nullable=False),
    sa.ForeignKeyConstraint(['company_id'], ['companies.id'], name=op.f('fk_recipe_code_counters_company_id_companies'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('company_id', name=op.f('pk_recipe_code_counters'))
    )
    op.create_table('recipes',
    sa.Column('code_number', sa.Integer(), nullable=False),
    sa.Column('recipe_type', sa.String(length=20), nullable=False),
    sa.Column('name', sa.String(length=120), nullable=False),
    sa.Column('normalized_name', sa.String(length=120), nullable=False),
    sa.Column('category_id', sa.UUID(), nullable=False),
    sa.Column('inventory_item_id', sa.UUID(), nullable=True),
    sa.Column('serving_container', sa.String(length=80), nullable=True),
    sa.Column('description', sa.Text(), nullable=True),
    sa.Column('yield_quantity', sa.Numeric(precision=14, scale=3), nullable=False),
    sa.Column('yield_unit', sa.String(length=2), nullable=False),
    sa.Column('yield_base', sa.Numeric(precision=20, scale=4), nullable=False),
    sa.Column('portions', sa.Integer(), nullable=False),
    sa.Column('prep_time_minutes', sa.Integer(), nullable=True),
    sa.Column('labor_cost', sa.Numeric(precision=12, scale=2), server_default=sa.text('0'), nullable=False),
    sa.Column('additional_costs', sa.Numeric(precision=12, scale=2), nullable=True),
    sa.Column('other_fees', sa.Numeric(precision=12, scale=2), nullable=True),
    sa.Column('losses_cost', sa.Numeric(precision=12, scale=2), nullable=True),
    sa.Column('markup', sa.Numeric(precision=5, scale=2), nullable=True),
    sa.Column('menu_price', sa.Numeric(precision=12, scale=2), nullable=True),
    sa.Column('is_active', sa.Boolean(), server_default=sa.text('true'), nullable=False),
    sa.Column('id', sa.UUID(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('company_id', sa.UUID(), nullable=False),
    sa.Column('created_by', sa.UUID(), nullable=False),
    sa.CheckConstraint("(recipe_type = 'final_dish' AND inventory_item_id IS NULL AND losses_cost IS NULL AND additional_costs IS NOT NULL AND other_fees IS NOT NULL AND markup IS NOT NULL AND menu_price IS NOT NULL) OR (recipe_type = 'sub_recipe' AND inventory_item_id IS NOT NULL AND losses_cost IS NOT NULL AND serving_container IS NULL AND additional_costs IS NULL AND other_fees IS NULL AND markup IS NULL AND menu_price IS NULL)", name=op.f('ck_recipes_type_fields_consistent')),
    sa.CheckConstraint("name <> ''", name=op.f('ck_recipes_name_not_blank')),
    sa.CheckConstraint("recipe_type IN ('final_dish', 'sub_recipe')", name=op.f('ck_recipes_recipe_type_valid')),
    sa.CheckConstraint("yield_unit IN ('kg', 'g', 'l', 'ml', 'un')", name=op.f('ck_recipes_yield_unit_valid')),
    sa.CheckConstraint('COALESCE(additional_costs, 0) >= 0 AND COALESCE(other_fees, 0) >= 0 AND COALESCE(losses_cost, 0) >= 0', name=op.f('ck_recipes_extra_costs_not_negative')),
    sa.CheckConstraint('code_number > 0', name=op.f('ck_recipes_code_number_positive')),
    sa.CheckConstraint('labor_cost >= 0', name=op.f('ck_recipes_labor_cost_not_negative')),
    sa.CheckConstraint('markup IS NULL OR markup > 0', name=op.f('ck_recipes_markup_positive')),
    sa.CheckConstraint('menu_price IS NULL OR menu_price > 0', name=op.f('ck_recipes_menu_price_positive')),
    sa.CheckConstraint('portions > 0', name=op.f('ck_recipes_portions_positive')),
    sa.CheckConstraint('prep_time_minutes IS NULL OR prep_time_minutes BETWEEN 0 AND 5999', name=op.f('ck_recipes_prep_time_valid')),
    sa.CheckConstraint('yield_quantity > 0 AND yield_base > 0', name=op.f('ck_recipes_yield_positive')),
    sa.ForeignKeyConstraint(['category_id'], ['recipe_categories.id'], name=op.f('fk_recipes_category_id_recipe_categories'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['company_id'], ['companies.id'], name=op.f('fk_recipes_company_id_companies'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['created_by'], ['users.id'], name=op.f('fk_recipes_created_by_users'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['inventory_item_id'], ['inventory_items.id'], name=op.f('fk_recipes_inventory_item_id_inventory_items'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_recipes')),
    sa.UniqueConstraint('company_id', 'code_number', name='uq_recipes_company_code_number'),
    sa.UniqueConstraint('company_id', 'normalized_name', name='uq_recipes_company_normalized_name'),
    sa.UniqueConstraint('inventory_item_id', name=op.f('uq_recipes_inventory_item_id'))
    )
    op.create_index(op.f('ix_recipes_category_id'), 'recipes', ['category_id'], unique=False)
    op.create_index(op.f('ix_recipes_company_id'), 'recipes', ['company_id'], unique=False)
    op.create_table('recipe_items',
    sa.Column('recipe_id', sa.UUID(), nullable=False),
    sa.Column('inventory_item_id', sa.UUID(), nullable=False),
    sa.Column('position', sa.Integer(), nullable=False),
    sa.Column('input_unit', sa.String(length=2), nullable=False),
    sa.Column('gross_quantity', sa.Numeric(precision=14, scale=3), nullable=False),
    sa.Column('net_quantity', sa.Numeric(precision=14, scale=3), nullable=False),
    sa.Column('correction_factor', sa.Numeric(precision=8, scale=4), nullable=False),
    sa.Column('gross_base', sa.Numeric(precision=20, scale=4), nullable=False),
    sa.Column('id', sa.UUID(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('company_id', sa.UUID(), nullable=False),
    sa.CheckConstraint("input_unit IN ('kg', 'g', 'l', 'ml', 'un')", name=op.f('ck_recipe_items_input_unit_valid')),
    sa.CheckConstraint('correction_factor >= 1', name=op.f('ck_recipe_items_correction_factor_min')),
    sa.CheckConstraint('gross_base > 0', name=op.f('ck_recipe_items_gross_base_positive')),
    sa.CheckConstraint('gross_quantity > 0 AND net_quantity > 0', name=op.f('ck_recipe_items_quantities_positive')),
    sa.CheckConstraint('net_quantity <= gross_quantity', name=op.f('ck_recipe_items_net_not_above_gross')),
    sa.ForeignKeyConstraint(['company_id'], ['companies.id'], name=op.f('fk_recipe_items_company_id_companies'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['inventory_item_id'], ['inventory_items.id'], name=op.f('fk_recipe_items_inventory_item_id_inventory_items'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['recipe_id'], ['recipes.id'], name=op.f('fk_recipe_items_recipe_id_recipes'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_recipe_items')),
    sa.UniqueConstraint('recipe_id', 'inventory_item_id', name='uq_recipe_items_recipe_item')
    )
    op.create_index(op.f('ix_recipe_items_company_id'), 'recipe_items', ['company_id'], unique=False)
    op.create_index('ix_recipe_items_company_item', 'recipe_items', ['company_id', 'inventory_item_id'], unique=False)
    op.create_index(op.f('ix_recipe_items_recipe_id'), 'recipe_items', ['recipe_id'], unique=False)
    op.create_table('recipe_steps',
    sa.Column('recipe_id', sa.UUID(), nullable=False),
    sa.Column('position', sa.Integer(), nullable=False),
    sa.Column('text', sa.Text(), nullable=False),
    sa.Column('id', sa.UUID(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('company_id', sa.UUID(), nullable=False),
    sa.CheckConstraint("text <> ''", name=op.f('ck_recipe_steps_text_not_blank')),
    sa.ForeignKeyConstraint(['company_id'], ['companies.id'], name=op.f('fk_recipe_steps_company_id_companies'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['recipe_id'], ['recipes.id'], name=op.f('fk_recipe_steps_recipe_id_recipes'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_recipe_steps')),
    sa.UniqueConstraint('recipe_id', 'position', name='uq_recipe_steps_recipe_position')
    )
    op.create_index(op.f('ix_recipe_steps_company_id'), 'recipe_steps', ['company_id'], unique=False)
    op.create_index(op.f('ix_recipe_steps_recipe_id'), 'recipe_steps', ['recipe_id'], unique=False)


def downgrade() -> None:
    op.drop_index(op.f('ix_recipe_steps_recipe_id'), table_name='recipe_steps')
    op.drop_index(op.f('ix_recipe_steps_company_id'), table_name='recipe_steps')
    op.drop_table('recipe_steps')
    op.drop_index(op.f('ix_recipe_items_recipe_id'), table_name='recipe_items')
    op.drop_index('ix_recipe_items_company_item', table_name='recipe_items')
    op.drop_index(op.f('ix_recipe_items_company_id'), table_name='recipe_items')
    op.drop_table('recipe_items')
    op.drop_index(op.f('ix_recipes_company_id'), table_name='recipes')
    op.drop_index(op.f('ix_recipes_category_id'), table_name='recipes')
    op.drop_table('recipes')
    op.drop_table('recipe_code_counters')
