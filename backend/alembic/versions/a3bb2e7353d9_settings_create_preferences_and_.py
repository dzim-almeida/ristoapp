"""settings: create preferences and parameters (Settings 01; settings decisions 25 to 27)

Revision ID: a3bb2e7353d9
Revises: 94508acac7a3
Create Date: 2026-12-02 01:53:11.493075

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'a3bb2e7353d9'
down_revision: Union[str, Sequence[str], None] = '94508acac7a3'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table('settings_parameter_versions',
    sa.Column('effective_from', sa.DateTime(timezone=True), nullable=False),
    sa.Column('cmv_profitable_below', sa.Numeric(precision=5, scale=2), nullable=False),
    sa.Column('cmv_alert_above', sa.Numeric(precision=5, scale=2), nullable=False),
    sa.Column('margin_critical_below', sa.Numeric(precision=5, scale=2), nullable=False),
    sa.Column('margin_target_above', sa.Numeric(precision=5, scale=2), nullable=False),
    sa.Column('default_markup', sa.Numeric(precision=5, scale=2), nullable=False),
    sa.Column('critical_stock_percent', sa.SmallInteger(), nullable=False),
    sa.Column('expiring_soon_hours', sa.SmallInteger(), nullable=False),
    sa.Column('reason', sa.String(length=300), nullable=True),
    sa.Column('created_by_name', sa.String(length=150), nullable=False),
    sa.Column('id', sa.UUID(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('company_id', sa.UUID(), nullable=False),
    sa.Column('created_by', sa.UUID(), nullable=False),
    sa.CheckConstraint('cmv_profitable_below < cmv_alert_above', name=op.f('ck_settings_parameter_versions_cmv_range')),
    sa.CheckConstraint('cmv_profitable_below > 0 AND cmv_alert_above < 100', name=op.f('ck_settings_parameter_versions_cmv_bounds')),
    sa.CheckConstraint('critical_stock_percent BETWEEN 1 AND 99', name=op.f('ck_settings_parameter_versions_critical_bounds')),
    sa.CheckConstraint('default_markup BETWEEN 1 AND 20', name=op.f('ck_settings_parameter_versions_markup_bounds')),
    sa.CheckConstraint('expiring_soon_hours BETWEEN 1 AND 720', name=op.f('ck_settings_parameter_versions_expiring_bounds')),
    sa.CheckConstraint('margin_critical_below < margin_target_above', name=op.f('ck_settings_parameter_versions_margin_range')),
    sa.CheckConstraint('margin_critical_below > 0 AND margin_target_above < 100', name=op.f('ck_settings_parameter_versions_margin_bounds')),
    sa.ForeignKeyConstraint(['company_id'], ['companies.id'], name=op.f('fk_settings_parameter_versions_company_id_companies'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['created_by'], ['users.id'], name=op.f('fk_settings_parameter_versions_created_by_users'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_settings_parameter_versions')),
    sa.UniqueConstraint('company_id', 'effective_from', name='uq_settings_parameter_versions_company_effective')
    )
    op.create_index('ix_settings_parameter_versions_company_effective', 'settings_parameter_versions', ['company_id', sa.literal_column('effective_from DESC')], unique=False)
    op.create_index(op.f('ix_settings_parameter_versions_company_id'), 'settings_parameter_versions', ['company_id'], unique=False)
    op.create_table('settings_user_preferences',
    sa.Column('user_id', sa.UUID(), nullable=False),
    sa.Column('theme', sa.String(length=10), server_default=sa.text("'light'"), nullable=False),
    sa.Column('id', sa.UUID(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint("theme IN ('light', 'dark', 'system')", name=op.f('ck_settings_user_preferences_theme_valid')),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], name=op.f('fk_settings_user_preferences_user_id_users'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_settings_user_preferences')),
    sa.UniqueConstraint('user_id', name=op.f('uq_settings_user_preferences_user_id'))
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_table('settings_user_preferences')
    op.drop_index(op.f('ix_settings_parameter_versions_company_id'), table_name='settings_parameter_versions')
    op.drop_index('ix_settings_parameter_versions_company_effective', table_name='settings_parameter_versions')
    op.drop_table('settings_parameter_versions')
