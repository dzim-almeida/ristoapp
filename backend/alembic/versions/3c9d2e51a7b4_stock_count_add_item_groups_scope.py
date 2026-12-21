"""stock_count add item_groups scope

Stock-Count 52 (remodeling decision 186): a partial count by item group. Only the CHECK of the scope changes
to accept `item_groups`; `categories` and `groups` stay valid because the old counts carry them. The downgrade
brings the previous CHECK back and fails, on purpose, while a count in `item_groups` exists (no data is erased).

Revision ID: 3c9d2e51a7b4
Revises: 7b8f707fa0d9
Create Date: 2026-12-21 16:05:00.000000

"""
from typing import Sequence, Union

from alembic import op


# revision identifiers, used by Alembic.
revision: str = '3c9d2e51a7b4'
down_revision: Union[str, Sequence[str], None] = '7b8f707fa0d9'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

_TABLE = 'stock_count_executions'
_CHECK = 'ck_stock_count_executions_scope_valid'


def upgrade() -> None:
    """Upgrade schema."""
    op.drop_constraint(op.f(_CHECK), _TABLE, type_='check')
    op.create_check_constraint(
        op.f(_CHECK), _TABLE, "scope IN ('routine', 'all', 'categories', 'groups', 'items', 'item_groups')"
    )


def downgrade() -> None:
    """Downgrade schema. Fails while a count in `item_groups` exists: it is the right behavior."""
    op.drop_constraint(op.f(_CHECK), _TABLE, type_='check')
    op.create_check_constraint(op.f(_CHECK), _TABLE, "scope IN ('routine', 'all', 'categories', 'groups', 'items')")
