"""auth: create cnpj lookups (Auth 19; settings decision 42)

Revision ID: b6c965a18e09
Revises: 8ce04bd30f32
Create Date: 2026-12-02 01:32:05.315420

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'b6c965a18e09'
down_revision: Union[str, Sequence[str], None] = '8ce04bd30f32'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table('auth_cnpj_lookups',
    sa.Column('ip', sa.String(length=64), nullable=False),
    sa.Column('requested_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('id', sa.UUID(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_auth_cnpj_lookups'))
    )
    op.create_index('ix_auth_cnpj_lookups_ip_requested', 'auth_cnpj_lookups', ['ip', 'requested_at'], unique=False)
    op.create_index('ix_auth_cnpj_lookups_requested_at', 'auth_cnpj_lookups', ['requested_at'], unique=False)


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_index('ix_auth_cnpj_lookups_requested_at', table_name='auth_cnpj_lookups')
    op.drop_index('ix_auth_cnpj_lookups_ip_requested', table_name='auth_cnpj_lookups')
    op.drop_table('auth_cnpj_lookups')
