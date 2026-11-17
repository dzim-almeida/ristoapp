"""production: add opened and closed device columns

Revision ID: 08920836af76
Revises: 4a3b278fd19d
Create Date: 2026-11-13 12:05:05.782042

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '08920836af76'
down_revision: Union[str, Sequence[str], None] = '4a3b278fd19d'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column('production_orders', sa.Column('opened_device_id', sa.UUID(), nullable=True))
    op.add_column('production_orders', sa.Column('closed_device_id', sa.UUID(), nullable=True))


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_column('production_orders', 'closed_device_id')
    op.drop_column('production_orders', 'opened_device_id')
