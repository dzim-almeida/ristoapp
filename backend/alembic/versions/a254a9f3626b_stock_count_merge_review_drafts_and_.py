"""stock_count: merge review drafts and sales day heads

Joins the two heads left by merging `develop` into the sales series: the drafts of the review
(`95598b92b5a7`, Stock-Count 64) and the last day of sales of a closing (`c8ffefdd8a8c`, Stock-Count 59).
Both chains start from `d953578246e2` and touch different tables, so their order does not matter and this
revision runs no operation.

Revision ID: a254a9f3626b
Revises: 95598b92b5a7, c8ffefdd8a8c
Create Date: 2026-12-31 15:03:02.377852

"""
from typing import Sequence, Union


# revision identifiers, used by Alembic.
revision: str = 'a254a9f3626b'
down_revision: Union[str, Sequence[str], None] = ('95598b92b5a7', 'c8ffefdd8a8c')
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""


def downgrade() -> None:
    """Downgrade schema."""
