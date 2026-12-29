"""production: labels read check and loss short items (Production 22)

`labels_read_confirmed`: the statement "labels read" of a completion whose recipe has a semi-prepared
item (count decision 157). `loss_short_item_ids`: the raw items a cancellation with a loss did not find
in the ledger (decision 158). Both null on the orders that exist.

Revision ID: c8c1681ad041
Revises: c7e41a9b5d08
Create Date: 2026-12-07 02:39:11.020993

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = 'c8c1681ad041'
down_revision: Union[str, Sequence[str], None] = 'c7e41a9b5d08'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column('production_orders', sa.Column('labels_read_confirmed', sa.Boolean(), nullable=True))
    op.add_column('production_orders', sa.Column('loss_short_item_ids', postgresql.JSONB(astext_type=sa.Text()), nullable=True))


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_column('production_orders', 'loss_short_item_ids')
    op.drop_column('production_orders', 'labels_read_confirmed')
