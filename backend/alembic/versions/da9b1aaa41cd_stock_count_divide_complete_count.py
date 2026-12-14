"""stock_count: divide the complete count by item groups

Revision ID: da9b1aaa41cd
Revises: 457aa0bc89c4
Create Date: 2026-12-14 09:56:41.300969

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'da9b1aaa41cd'
down_revision: Union[str, Sequence[str], None] = '457aa0bc89c4'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

TABLE = 'stock_count_execution_groups'


def upgrade() -> None:
    """A frozen group comes from a count group or, in a complete count, from an item group (Stock-Count 38)."""
    op.add_column(TABLE, sa.Column('inventory_group_id', sa.UUID(), nullable=True))
    op.alter_column(TABLE, 'group_id', existing_type=sa.UUID(), nullable=True)
    op.create_index(op.f('ix_stock_count_execution_groups_inventory_group_id'), TABLE, ['inventory_group_id'], unique=False)
    op.create_unique_constraint('uq_stock_count_execution_groups_inventory_group', TABLE, ['execution_id', 'inventory_group_id'])
    # Every row of today comes from a count group
    op.create_check_constraint('one_source', TABLE, '(group_id IS NULL) <> (inventory_group_id IS NULL)')


def downgrade() -> None:
    """Drops the groups of the complete counts (they have no count group): their items stay, the count goes
    back to one list. The links of the groups go with them (ON DELETE CASCADE)."""
    op.drop_constraint('one_source', TABLE, type_='check')
    op.execute(sa.text(f'DELETE FROM {TABLE} WHERE group_id IS NULL'))
    op.drop_constraint('uq_stock_count_execution_groups_inventory_group', TABLE, type_='unique')
    op.drop_index(op.f('ix_stock_count_execution_groups_inventory_group_id'), table_name=TABLE)
    op.alter_column(TABLE, 'group_id', existing_type=sa.UUID(), nullable=False)
    op.drop_column(TABLE, 'inventory_group_id')
