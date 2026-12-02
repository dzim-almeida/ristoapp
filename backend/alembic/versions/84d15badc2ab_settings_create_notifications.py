"""settings: create notifications (Settings 03; settings decisions 23, 24 and 38)

Revision ID: 84d15badc2ab
Revises: 85a0a8e2482a
Create Date: 2026-12-02 09:53:12.441011

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '84d15badc2ab'
down_revision: Union[str, Sequence[str], None] = '85a0a8e2482a'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table('settings_notification_preferences',
    sa.Column('user_id', sa.UUID(), nullable=False),
    sa.Column('kind', sa.String(length=20), nullable=False),
    sa.Column('enabled', sa.Boolean(), nullable=False),
    sa.Column('id', sa.UUID(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint("kind IN ('stock_low', 'lot_expiring')", name=op.f('ck_settings_notification_preferences_kind_optional')),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], name=op.f('fk_settings_notification_preferences_user_id_users'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_settings_notification_preferences')),
    sa.UniqueConstraint('user_id', 'kind', name='uq_settings_notification_preferences_user_kind')
    )
    op.create_table('settings_notification_sweeps',
    sa.Column('company_id', sa.UUID(), nullable=False),
    sa.Column('swept_at', sa.DateTime(timezone=True), nullable=False),
    sa.ForeignKeyConstraint(['company_id'], ['companies.id'], name=op.f('fk_settings_notification_sweeps_company_id_companies'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('company_id', name=op.f('pk_settings_notification_sweeps'))
    )
    op.create_table('settings_notifications',
    sa.Column('user_id', sa.UUID(), nullable=False),
    sa.Column('kind', sa.String(length=20), nullable=False),
    sa.Column('entity_type', sa.String(length=10), nullable=False),
    sa.Column('entity_id', sa.UUID(), nullable=False),
    sa.Column('title', sa.String(length=200), nullable=False),
    sa.Column('detail', sa.String(length=300), nullable=False),
    sa.Column('due_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('read_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('id', sa.UUID(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('company_id', sa.UUID(), nullable=False),
    sa.CheckConstraint("entity_type IN ('item', 'lot')", name=op.f('ck_settings_notifications_entity_type_valid')),
    sa.CheckConstraint("kind IN ('stock_low', 'stock_critical', 'lot_expiring', 'lot_expired')", name=op.f('ck_settings_notifications_kind_valid')),
    sa.ForeignKeyConstraint(['company_id'], ['companies.id'], name=op.f('fk_settings_notifications_company_id_companies'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], name=op.f('fk_settings_notifications_user_id_users'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_settings_notifications'))
    )
    op.create_index('ix_settings_notifications_company_created', 'settings_notifications', ['company_id', 'created_at'], unique=False)
    op.create_index(op.f('ix_settings_notifications_company_id'), 'settings_notifications', ['company_id'], unique=False)
    op.create_index('ix_settings_notifications_user_created', 'settings_notifications', ['user_id', 'created_at'], unique=False)
    op.create_index('uq_settings_notifications_lot_once', 'settings_notifications', ['user_id', 'kind', 'entity_id'], unique=True, postgresql_where=sa.text("entity_type = 'lot'"))


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_index('uq_settings_notifications_lot_once', table_name='settings_notifications', postgresql_where=sa.text("entity_type = 'lot'"))
    op.drop_index('ix_settings_notifications_user_created', table_name='settings_notifications')
    op.drop_index(op.f('ix_settings_notifications_company_id'), table_name='settings_notifications')
    op.drop_index('ix_settings_notifications_company_created', table_name='settings_notifications')
    op.drop_table('settings_notifications')
    op.drop_table('settings_notification_sweeps')
    op.drop_table('settings_notification_preferences')
