"""dashboard: merge dashboard and develop heads

Joins the two heads left by merging `develop` into `feat/dashboard`: the merge of the sales remodel
(`704806558b05`) and the color position of the item groups (`e6a3c91d7f52`, Inventory 66). They touch
different columns, so their order does not matter and this revision runs no operation.

Revision ID: 3bfe3babe9a6
Revises: 704806558b05, e6a3c91d7f52
Create Date: 2026-12-31 19:43:11.688262

"""
from typing import Sequence, Union



# revision identifiers, used by Alembic.
revision: str = '3bfe3babe9a6'
down_revision: Union[str, Sequence[str], None] = ('704806558b05', 'e6a3c91d7f52')
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""


def downgrade() -> None:
    """Downgrade schema."""
