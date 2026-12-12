"""recipes: create category groups (Tech-spec 20; groups decision 9)

The recipe categories join the two fixed groups, dish ("Pratos") and production ("Produção").
Each category is linked to the groups of the recipe types already using it; a category without
recipes stays without a group (D7). No limit is applied (decision 2).

Revision ID: ea03d8e7e882
Revises: e613dfa46e9b
Create Date: 2026-12-12 20:43:17.576679

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'ea03d8e7e882'
down_revision: Union[str, Sequence[str], None] = 'e613dfa46e9b'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table('recipe_category_groups',
    sa.Column('category_id', sa.UUID(), nullable=False),
    sa.Column('recipe_group', sa.String(length=20), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('id', sa.UUID(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('company_id', sa.UUID(), nullable=False),
    sa.Column('created_by', sa.UUID(), nullable=False),
    sa.CheckConstraint("recipe_group IN ('dish', 'production')", name=op.f('ck_recipe_category_groups_group_valid')),
    sa.ForeignKeyConstraint(['category_id'], ['recipe_categories.id'], name=op.f('fk_recipe_category_groups_category_id_recipe_categories'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['company_id'], ['companies.id'], name=op.f('fk_recipe_category_groups_company_id_companies'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['created_by'], ['users.id'], name=op.f('fk_recipe_category_groups_created_by_users'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_recipe_category_groups')),
    sa.UniqueConstraint('category_id', 'recipe_group', name='uq_recipe_category_groups_category_group')
    )
    op.create_index('ix_recipe_category_groups_company_group', 'recipe_category_groups', ['company_id', 'recipe_group'], unique=False)
    op.create_index(op.f('ix_recipe_category_groups_company_id'), 'recipe_category_groups', ['company_id'], unique=False)
    op.execute(sa.text("""
        INSERT INTO recipe_category_groups (company_id, created_by, category_id, recipe_group)
        SELECT DISTINCT rc.company_id, rc.created_by, rc.id,
               CASE r.recipe_type WHEN 'final_dish' THEN 'dish' ELSE 'production' END
        FROM recipes r JOIN recipe_categories rc ON rc.id = r.category_id
    """))


def downgrade() -> None:
    op.drop_index(op.f('ix_recipe_category_groups_company_id'), table_name='recipe_category_groups')
    op.drop_index('ix_recipe_category_groups_company_group', table_name='recipe_category_groups')
    op.drop_table('recipe_category_groups')
