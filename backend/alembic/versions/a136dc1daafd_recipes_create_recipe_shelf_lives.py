"""recipes: create recipe shelf lives (Tech-spec 10; production decisions 53 and 56)

One period per conservation mode a sub-recipe accepts, in hours. Existing recipes get no
rows: they are "Sem validade" until edited (decision 56).

Revision ID: a136dc1daafd
Revises: f8883c6f2e2f
Create Date: 2026-11-05 17:59:21.445676

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'a136dc1daafd'
down_revision: Union[str, Sequence[str], None] = 'f8883c6f2e2f'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table('recipe_shelf_lives',
    sa.Column('recipe_id', sa.UUID(), nullable=False),
    sa.Column('conservation_mode_id', sa.UUID(), nullable=False),
    sa.Column('position', sa.Integer(), nullable=False),
    sa.Column('shelf_life_hours', sa.Integer(), nullable=False),
    sa.Column('id', sa.UUID(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('company_id', sa.UUID(), nullable=False),
    sa.CheckConstraint('shelf_life_hours BETWEEN 1 AND 8760', name=op.f('ck_recipe_shelf_lives_hours_valid')),
    sa.ForeignKeyConstraint(['company_id'], ['companies.id'], name=op.f('fk_recipe_shelf_lives_company_id_companies'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['conservation_mode_id'], ['conservation_modes.id'], name=op.f('fk_recipe_shelf_lives_conservation_mode_id_conservation_modes'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['recipe_id'], ['recipes.id'], name=op.f('fk_recipe_shelf_lives_recipe_id_recipes'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_recipe_shelf_lives')),
    sa.UniqueConstraint('recipe_id', 'conservation_mode_id', name='uq_recipe_shelf_lives_mode'),
    sa.UniqueConstraint('recipe_id', 'position', name='uq_recipe_shelf_lives_position')
    )
    op.create_index(op.f('ix_recipe_shelf_lives_company_id'), 'recipe_shelf_lives', ['company_id'], unique=False)
    op.create_index(op.f('ix_recipe_shelf_lives_conservation_mode_id'), 'recipe_shelf_lives', ['conservation_mode_id'], unique=False)
    op.create_index(op.f('ix_recipe_shelf_lives_recipe_id'), 'recipe_shelf_lives', ['recipe_id'], unique=False)


def downgrade() -> None:
    op.drop_index(op.f('ix_recipe_shelf_lives_recipe_id'), table_name='recipe_shelf_lives')
    op.drop_index(op.f('ix_recipe_shelf_lives_conservation_mode_id'), table_name='recipe_shelf_lives')
    op.drop_index(op.f('ix_recipe_shelf_lives_company_id'), table_name='recipe_shelf_lives')
    op.drop_table('recipe_shelf_lives')
