"""inventory: add item is_resale (Inventory 24; sales decision 28)

Marks the raw items sold as they come (drinks, ready desserts). A semi-prepared item is never
a resale item. The flag is configuration, not history: the downgrade drops it.

Revision ID: 2189bbaa3a5c
Revises: 3c7a91d4e5b2
Create Date: 2026-11-19 12:18:12.148625

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '2189bbaa3a5c'
down_revision: Union[str, Sequence[str], None] = '3c7a91d4e5b2'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column('inventory_items', sa.Column('is_resale', sa.Boolean(), server_default=sa.text('false'), nullable=False))
    op.create_check_constraint('resale_only_raw', 'inventory_items', "kind = 'raw' OR is_resale = false")


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_constraint(op.f('ck_inventory_items_resale_only_raw'), 'inventory_items', type_='check')
    op.drop_column('inventory_items', 'is_resale')
