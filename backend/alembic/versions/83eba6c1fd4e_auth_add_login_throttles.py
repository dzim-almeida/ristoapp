"""auth: add login throttles

Adds `login_throttles`, the attempt counters of the password checks (Auth 25). No company_id and
no foreign key: a bucket exists for e-mails that belong to nobody.

Revision ID: 83eba6c1fd4e
Revises: 97bfa26ed333
Create Date: 2027-01-02 14:00:24.608526

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '83eba6c1fd4e'
down_revision: Union[str, Sequence[str], None] = '97bfa26ed333'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table('login_throttles',
    sa.Column('scope', sa.String(length=20), nullable=False),
    sa.Column('key_hash', sa.String(length=64), nullable=False),
    sa.Column('subject_hash', sa.String(length=64), nullable=False),
    sa.Column('attempts', sa.Integer(), server_default=sa.text('0'), nullable=False),
    sa.Column('window_started_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('last_attempt_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('lock_level', sa.SmallInteger(), server_default=sa.text('0'), nullable=False),
    sa.Column('locked_until', sa.DateTime(timezone=True), nullable=True),
    sa.Column('id', sa.UUID(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint('attempts >= 0', name=op.f('ck_login_throttles_attempts_not_negative')),
    sa.CheckConstraint('lock_level >= 0', name=op.f('ck_login_throttles_lock_level_not_negative')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_login_throttles')),
    sa.UniqueConstraint('key_hash', name=op.f('uq_login_throttles_key_hash'))
    )
    op.create_index(op.f('ix_login_throttles_last_attempt_at'), 'login_throttles', ['last_attempt_at'], unique=False)
    op.create_index(op.f('ix_login_throttles_subject_hash'), 'login_throttles', ['subject_hash'], unique=False)


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_index(op.f('ix_login_throttles_subject_hash'), table_name='login_throttles')
    op.drop_index(op.f('ix_login_throttles_last_attempt_at'), table_name='login_throttles')
    op.drop_table('login_throttles')
