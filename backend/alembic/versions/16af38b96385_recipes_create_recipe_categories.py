"""recipes: create recipe_categories (tech-spec decision 25)

Revision ID: 16af38b96385
Revises: b22cac0d0741
Create Date: 2026-10-22 19:41:26.844583

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '16af38b96385'
down_revision: Union[str, Sequence[str], None] = 'b22cac0d0741'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table('recipe_categories',
    sa.Column('name', sa.String(length=80), nullable=False),
    sa.Column('normalized_name', sa.String(length=80), nullable=False),
    sa.Column('is_active', sa.Boolean(), server_default=sa.text('true'), nullable=False),
    sa.Column('id', sa.UUID(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('company_id', sa.UUID(), nullable=False),
    sa.Column('created_by', sa.UUID(), nullable=False),
    sa.CheckConstraint("name <> ''", name=op.f('ck_recipe_categories_name_not_blank')),
    sa.ForeignKeyConstraint(['company_id'], ['companies.id'], name=op.f('fk_recipe_categories_company_id_companies'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['created_by'], ['users.id'], name=op.f('fk_recipe_categories_created_by_users'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_recipe_categories')),
    sa.UniqueConstraint('company_id', 'normalized_name', name='uq_recipe_categories_company_normalized_name')
    )
    op.create_index(op.f('ix_recipe_categories_company_id'), 'recipe_categories', ['company_id'], unique=False)


def downgrade() -> None:
    op.drop_index(op.f('ix_recipe_categories_company_id'), table_name='recipe_categories')
    op.drop_table('recipe_categories')
