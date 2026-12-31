"""auth: merge password reset codes with develop

Joins the two heads left by merging `develop` into `feat/auth`: the password reset codes
(`1af3ac05cf25`, Auth 19) and the stock-count head (`3ae8ca4c588e`). Both start from
`6eefddedecbd` and touch different tables, so their order does not matter and this
revision runs no operation.

Revision ID: f119b0841ec0
Revises: 1af3ac05cf25, 3ae8ca4c588e
Create Date: 2026-12-29 18:14:03.435245

"""
from typing import Sequence, Union


# revision identifiers, used by Alembic.
revision: str = 'f119b0841ec0'
down_revision: Union[str, Sequence[str], None] = ('1af3ac05cf25', '3ae8ca4c588e')
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""


def downgrade() -> None:
    """Downgrade schema."""
