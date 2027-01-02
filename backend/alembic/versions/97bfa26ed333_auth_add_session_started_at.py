"""auth: add session_started_at

Adds `refresh_tokens.session_started_at`, the base of the absolute cap of a session (Auth 24). The
sessions that already exist count it from the creation of their current token: nobody is signed out.

Revision ID: 97bfa26ed333
Revises: 39023720fef9
Create Date: 2027-01-02 13:36:00.658979

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '97bfa26ed333'
down_revision: Union[str, Sequence[str], None] = '39023720fef9'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    # Nullable first: added with the default, the old rows would all start now
    op.add_column('refresh_tokens', sa.Column('session_started_at', sa.DateTime(timezone=True), nullable=True))
    op.execute(sa.text('UPDATE refresh_tokens SET session_started_at = created_at'))
    op.alter_column(
        'refresh_tokens', 'session_started_at', server_default=sa.text('now()'), nullable=False
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_column('refresh_tokens', 'session_started_at')
