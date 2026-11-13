"""operational: add pins, lockouts and device pin failures

Revision ID: 4a3b278fd19d
Revises: e71faa1b9ae8
Create Date: 2026-11-13 11:50:34.987741

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '4a3b278fd19d'
down_revision: Union[str, Sequence[str], None] = 'e71faa1b9ae8'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table('operator_lockouts',
    sa.Column('user_id', sa.UUID(), nullable=False),
    sa.Column('failed_count', sa.Integer(), server_default=sa.text('0'), nullable=False),
    sa.Column('lock_level', sa.Integer(), server_default=sa.text('0'), nullable=False),
    sa.Column('locked_until', sa.DateTime(timezone=True), nullable=True),
    sa.Column('company_id', sa.UUID(), nullable=False),
    sa.CheckConstraint('failed_count >= 0', name=op.f('ck_operator_lockouts_failed_count_not_negative')),
    sa.CheckConstraint('lock_level BETWEEN 0 AND 3', name=op.f('ck_operator_lockouts_lock_level_valid')),
    sa.ForeignKeyConstraint(['company_id'], ['companies.id'], name=op.f('fk_operator_lockouts_company_id_companies'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], name=op.f('fk_operator_lockouts_user_id_users'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('user_id', name=op.f('pk_operator_lockouts'))
    )
    op.create_index(op.f('ix_operator_lockouts_company_id'), 'operator_lockouts', ['company_id'], unique=False)
    op.create_table('operator_pins',
    sa.Column('user_id', sa.UUID(), nullable=False),
    sa.Column('pin_hash', sa.String(length=255), nullable=False),
    sa.Column('pin_set_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('company_id', sa.UUID(), nullable=False),
    sa.ForeignKeyConstraint(['company_id'], ['companies.id'], name=op.f('fk_operator_pins_company_id_companies'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], name=op.f('fk_operator_pins_user_id_users'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('user_id', name=op.f('pk_operator_pins'))
    )
    op.create_index(op.f('ix_operator_pins_company_id'), 'operator_pins', ['company_id'], unique=False)
    op.create_table('device_pin_failures',
    sa.Column('device_id', sa.UUID(), nullable=False),
    sa.Column('failed_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('id', sa.UUID(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.ForeignKeyConstraint(['device_id'], ['operational_devices.id'], name=op.f('fk_device_pin_failures_device_id_operational_devices'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_device_pin_failures'))
    )
    op.create_index('ix_device_pin_failures_device_failed', 'device_pin_failures', ['device_id', 'failed_at'], unique=False)
    op.alter_column('operational_device_events', 'device_id',
               existing_type=sa.UUID(),
               nullable=True)
    op.add_column('operational_devices', sa.Column('actions_locked_until', sa.DateTime(timezone=True), nullable=True))


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_column('operational_devices', 'actions_locked_until')
    # Events without a device (PIN changes) cannot survive the NOT NULL of the previous revision
    op.execute(sa.text("DELETE FROM operational_device_events WHERE device_id IS NULL"))
    op.alter_column('operational_device_events', 'device_id',
               existing_type=sa.UUID(),
               nullable=False)
    op.drop_index('ix_device_pin_failures_device_failed', table_name='device_pin_failures')
    op.drop_table('device_pin_failures')
    op.drop_index(op.f('ix_operator_pins_company_id'), table_name='operator_pins')
    op.drop_table('operator_pins')
    op.drop_index(op.f('ix_operator_lockouts_company_id'), table_name='operator_lockouts')
    op.drop_table('operator_lockouts')
