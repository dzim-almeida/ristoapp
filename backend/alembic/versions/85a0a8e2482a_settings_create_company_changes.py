"""settings: create company changes (Settings 02; settings decisions 29 and 35)

Revision ID: 85a0a8e2482a
Revises: a3bb2e7353d9
Create Date: 2026-12-02 01:58:07.031603

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = '85a0a8e2482a'
down_revision: Union[str, Sequence[str], None] = 'a3bb2e7353d9'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table('settings_company_changes',
    sa.Column('changed_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('changed_by_name', sa.String(length=150), nullable=False),
    sa.Column('reason', sa.String(length=300), nullable=True),
    sa.Column('changes', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
    sa.Column('id', sa.UUID(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('company_id', sa.UUID(), nullable=False),
    sa.Column('created_by', sa.UUID(), nullable=False),
    sa.ForeignKeyConstraint(['company_id'], ['companies.id'], name=op.f('fk_settings_company_changes_company_id_companies'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['created_by'], ['users.id'], name=op.f('fk_settings_company_changes_created_by_users'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_settings_company_changes'))
    )
    op.create_index('ix_settings_company_changes_company_changed', 'settings_company_changes', ['company_id', 'changed_at'], unique=False)
    op.create_index(op.f('ix_settings_company_changes_company_id'), 'settings_company_changes', ['company_id'], unique=False)


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_index(op.f('ix_settings_company_changes_company_id'), table_name='settings_company_changes')
    op.drop_index('ix_settings_company_changes_company_changed', table_name='settings_company_changes')
    op.drop_table('settings_company_changes')
