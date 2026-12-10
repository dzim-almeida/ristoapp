"""inventory: merge import limits and stock count heads

Joins the two heads left by merging `develop` into the stock-count series: the pending stock limits
of the item import (`e41b9ac7026d`, Inventory 43) and the stock-count series chain (`c8c1681ad041`).
Both start from `6eefddedecbd` and touch different columns, so their order does not matter and this
revision runs no operation.

Revision ID: a5ec30c7b330
Revises: c8c1681ad041, e41b9ac7026d
Create Date: 2026-12-10 19:38:41.057469

"""
from typing import Sequence, Union


# revision identifiers, used by Alembic.
revision: str = 'a5ec30c7b330'
down_revision: Union[str, Sequence[str], None] = ('c8c1681ad041', 'e41b9ac7026d')
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    pass


def downgrade() -> None:
    """Downgrade schema."""
    pass
