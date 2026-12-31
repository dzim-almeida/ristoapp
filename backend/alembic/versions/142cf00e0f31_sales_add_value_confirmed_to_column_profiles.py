"""sales: add value confirmed to column profiles (Sales 30 §6.5; decision 232)

The saved profiles stay false: they are asked once, if there is a doubt about the value column.

Revision ID: 142cf00e0f31
Revises: c8ffefdd8a8c
Create Date: 2026-12-31 12:04:02.150668

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '142cf00e0f31'
down_revision: Union[str, Sequence[str], None] = 'c8ffefdd8a8c'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column('sale_column_profiles', sa.Column('value_confirmed', sa.Boolean(), server_default=sa.text('false'), nullable=False))


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_column('sale_column_profiles', 'value_confirmed')
