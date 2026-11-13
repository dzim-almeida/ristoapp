"""operational: create devices, pairing and events

Revision ID: e71faa1b9ae8
Revises: f0803b682216
Create Date: 2026-11-13 11:41:02.020396

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = 'e71faa1b9ae8'
down_revision: Union[str, Sequence[str], None] = 'f0803b682216'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table('operational_pairing_attempts',
    sa.Column('ip', sa.String(length=45), nullable=False),
    sa.Column('failed_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('id', sa.UUID(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_operational_pairing_attempts'))
    )
    op.create_index('ix_operational_pairing_attempts_failed_at', 'operational_pairing_attempts', ['failed_at'], unique=False)
    op.create_index('ix_operational_pairing_attempts_ip_failed', 'operational_pairing_attempts', ['ip', 'failed_at'], unique=False)
    op.create_table('operational_devices',
    sa.Column('name', sa.String(length=60), nullable=False),
    sa.Column('status', sa.String(length=20), server_default=sa.text("'pending'"), nullable=False),
    sa.Column('token_hash', sa.String(length=64), nullable=True),
    sa.Column('paired_by', sa.UUID(), nullable=True),
    sa.Column('paired_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('revoked_by', sa.UUID(), nullable=True),
    sa.Column('revoked_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('last_seen_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('id', sa.UUID(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('company_id', sa.UUID(), nullable=False),
    sa.Column('created_by', sa.UUID(), nullable=False),
    sa.CheckConstraint("status <> 'active' OR token_hash IS NOT NULL", name=op.f('ck_operational_devices_active_with_token')),
    sa.CheckConstraint("status <> 'pending' OR token_hash IS NULL", name=op.f('ck_operational_devices_pending_without_token')),
    sa.CheckConstraint("status <> 'revoked' OR revoked_at IS NOT NULL", name=op.f('ck_operational_devices_revoked_with_date')),
    sa.CheckConstraint("status IN ('pending', 'active', 'revoked')", name=op.f('ck_operational_devices_status_valid')),
    sa.ForeignKeyConstraint(['company_id'], ['companies.id'], name=op.f('fk_operational_devices_company_id_companies'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['created_by'], ['users.id'], name=op.f('fk_operational_devices_created_by_users'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['paired_by'], ['users.id'], name=op.f('fk_operational_devices_paired_by_users'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['revoked_by'], ['users.id'], name=op.f('fk_operational_devices_revoked_by_users'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_operational_devices')),
    sa.UniqueConstraint('token_hash', name=op.f('uq_operational_devices_token_hash'))
    )
    op.create_index(op.f('ix_operational_devices_company_id'), 'operational_devices', ['company_id'], unique=False)
    op.create_index('uq_operational_devices_company_name', 'operational_devices', ['company_id', sa.literal_column('lower(name)')], unique=True, postgresql_where=sa.text("status <> 'revoked'"))
    op.create_table('operational_device_events',
    sa.Column('device_id', sa.UUID(), nullable=False),
    sa.Column('operator_id', sa.UUID(), nullable=True),
    sa.Column('actor_user_id', sa.UUID(), nullable=True),
    sa.Column('type', sa.String(length=40), nullable=False),
    sa.Column('details', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('id', sa.UUID(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('company_id', sa.UUID(), nullable=False),
    sa.ForeignKeyConstraint(['actor_user_id'], ['users.id'], name=op.f('fk_operational_device_events_actor_user_id_users'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['company_id'], ['companies.id'], name=op.f('fk_operational_device_events_company_id_companies'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['device_id'], ['operational_devices.id'], name=op.f('fk_operational_device_events_device_id_operational_devices'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['operator_id'], ['users.id'], name=op.f('fk_operational_device_events_operator_id_users'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_operational_device_events'))
    )
    op.create_index(op.f('ix_operational_device_events_company_id'), 'operational_device_events', ['company_id'], unique=False)
    op.create_index('ix_operational_device_events_company_type', 'operational_device_events', ['company_id', 'type', 'created_at'], unique=False)
    op.create_index(op.f('ix_operational_device_events_device_id'), 'operational_device_events', ['device_id'], unique=False)
    op.create_table('operational_pairing_codes',
    sa.Column('device_id', sa.UUID(), nullable=False),
    sa.Column('code_hash', sa.String(length=64), nullable=False),
    sa.Column('expires_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('used_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('invalidated_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('id', sa.UUID(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('company_id', sa.UUID(), nullable=False),
    sa.Column('created_by', sa.UUID(), nullable=False),
    sa.ForeignKeyConstraint(['company_id'], ['companies.id'], name=op.f('fk_operational_pairing_codes_company_id_companies'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['created_by'], ['users.id'], name=op.f('fk_operational_pairing_codes_created_by_users'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['device_id'], ['operational_devices.id'], name=op.f('fk_operational_pairing_codes_device_id_operational_devices'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_operational_pairing_codes')),
    sa.UniqueConstraint('code_hash', name=op.f('uq_operational_pairing_codes_code_hash'))
    )
    op.create_index(op.f('ix_operational_pairing_codes_company_id'), 'operational_pairing_codes', ['company_id'], unique=False)
    op.create_index('ix_operational_pairing_codes_device', 'operational_pairing_codes', ['device_id'], unique=False)


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_index('ix_operational_pairing_codes_device', table_name='operational_pairing_codes')
    op.drop_index(op.f('ix_operational_pairing_codes_company_id'), table_name='operational_pairing_codes')
    op.drop_table('operational_pairing_codes')
    op.drop_index(op.f('ix_operational_device_events_device_id'), table_name='operational_device_events')
    op.drop_index('ix_operational_device_events_company_type', table_name='operational_device_events')
    op.drop_index(op.f('ix_operational_device_events_company_id'), table_name='operational_device_events')
    op.drop_table('operational_device_events')
    op.drop_index('uq_operational_devices_company_name', table_name='operational_devices', postgresql_where=sa.text("status <> 'revoked'"))
    op.drop_index(op.f('ix_operational_devices_company_id'), table_name='operational_devices')
    op.drop_table('operational_devices')
    op.drop_index('ix_operational_pairing_attempts_ip_failed', table_name='operational_pairing_attempts')
    op.drop_index('ix_operational_pairing_attempts_failed_at', table_name='operational_pairing_attempts')
    op.drop_table('operational_pairing_attempts')
