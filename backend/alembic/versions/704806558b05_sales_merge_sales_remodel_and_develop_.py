"""sales: merge sales remodel and develop heads

Joins the two heads left by merging `feat/sales-cmv`, already with `develop`, into the remodel of the sales
screens: the confirmation of the revenue (`a77b57b483d2`, Sales 31) and the previous merge (`a254a9f3626b`).
They touch different tables, so their order does not matter and this revision runs no operation.

Revision ID: 704806558b05
Revises: a77b57b483d2, a254a9f3626b
Create Date: 2026-12-31 15:12:09.715735

"""
from typing import Sequence, Union


# revision identifiers, used by Alembic.
revision: str = '704806558b05'
down_revision: Union[str, Sequence[str], None] = ('a77b57b483d2', 'a254a9f3626b')
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""


def downgrade() -> None:
    """Downgrade schema."""
