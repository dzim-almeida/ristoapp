"""auth: add refresh token revoke reason (Auth 21; settings decision 33)

Nullable and not backfilled: tokens revoked before it keep the old reuse rule (Auth 21 D1).

Revision ID: 94508acac7a3
Revises: b6c965a18e09
Create Date: 2026-12-02 01:41:54.670412

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '94508acac7a3'
down_revision: Union[str, Sequence[str], None] = 'b6c965a18e09'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


# Frozen copy of RevokeReason: a migration never imports application code
REASONS = (
    "'rotated', 'logout', 'replaced_by_login', 'invalid_context', 'reuse', 'member_access', "
    "'temporary_password', 'password_changed', 'ended_by_user'"
)


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column('refresh_tokens', sa.Column('revoke_reason', sa.String(length=30), nullable=True))
    op.create_check_constraint(
        op.f('ck_refresh_tokens_revoke_reason_valid'), 'refresh_tokens', f"revoke_reason IN ({REASONS})"
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_constraint(op.f('ck_refresh_tokens_revoke_reason_valid'), 'refresh_tokens', type_='check')
    op.drop_column('refresh_tokens', 'revoke_reason')
