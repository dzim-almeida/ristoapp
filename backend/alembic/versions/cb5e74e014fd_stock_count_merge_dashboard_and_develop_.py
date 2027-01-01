"""stock_count: merge dashboard and develop heads

Joins the two heads left by merging `develop` into `feat/dashboard` again: the earlier merge of both
(`3bfe3babe9a6`) and the event of a reopened card (`a7d2c9f4b1e3`, Stock-Count 71). They touch
different tables, so their order does not matter and this revision runs no operation.

Revision ID: cb5e74e014fd
Revises: 3bfe3babe9a6, a7d2c9f4b1e3
Create Date: 2027-01-01 00:55:00.000000

"""
from typing import Sequence, Union



# revision identifiers, used by Alembic.
revision: str = 'cb5e74e014fd'
down_revision: Union[str, Sequence[str], None] = ('3bfe3babe9a6', 'a7d2c9f4b1e3')
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""


def downgrade() -> None:
    """Downgrade schema."""
