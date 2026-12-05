"""stock count: add routines of all items (Stock-Count 25)

The downgrade leaves the routines of all items without groups: they refuse to start until edited.

Revision ID: c8e4713b5a90
Revises: b5d82a6f3e17
Create Date: 2026-12-01 21:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'c8e4713b5a90'
down_revision: Union[str, Sequence[str], None] = 'b5d82a6f3e17'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "stock_count_routines", sa.Column("all_items", sa.Boolean(), server_default=sa.text("false"), nullable=False)
    )


def downgrade() -> None:
    op.drop_column("stock_count_routines", "all_items")
