"""inventory: add group cmv flag

Revision ID: 457aa0bc89c4
Revises: ca51f522588d
Create Date: 2026-12-13 19:52:40.985878

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '457aa0bc89c4'
down_revision: Union[str, Sequence[str], None] = 'ca51f522588d'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column('inventory_groups', sa.Column('counts_in_cmv', sa.Boolean(), server_default=sa.text('true'), nullable=False))


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_column('inventory_groups', 'counts_in_cmv')
