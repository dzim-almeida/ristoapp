"""stock_count: merge remodel and item replacement heads

Joins the two heads left by merging `develop` into the stock-count remodeling: the archive of the
routines (`5e8a1d4b7c93`, Stock-Count 53) and the item replacements (`9c1e5a7f3b28`, Inventory 62).
Both start from `7d6ec646cf40` and touch different tables, so their order does not matter and this
revision runs no operation.

Revision ID: 3ae8ca4c588e
Revises: 5e8a1d4b7c93, 9c1e5a7f3b28
Create Date: 2026-12-25 00:19:17.406160

"""
from typing import Sequence, Union


# revision identifiers, used by Alembic.
revision: str = '3ae8ca4c588e'
down_revision: Union[str, Sequence[str], None] = ('5e8a1d4b7c93', '9c1e5a7f3b28')
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""


def downgrade() -> None:
    """Downgrade schema."""
