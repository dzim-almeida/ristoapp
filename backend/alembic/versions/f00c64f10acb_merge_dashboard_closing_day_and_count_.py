"""merge dashboard closing day and count cycles heads

Revision ID: f00c64f10acb
Revises: 7bc732d4d19a, c8c1681ad041
Create Date: 2026-12-07 17:28:38.836931

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'f00c64f10acb'
down_revision: Union[str, Sequence[str], None] = ('7bc732d4d19a', 'c8c1681ad041')
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    pass


def downgrade() -> None:
    """Downgrade schema."""
    pass
