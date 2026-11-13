"""operational: add operator selections

Revision ID: 20954fe6c0e1
Revises: 08920836af76
Create Date: 2026-11-13 12:09:08.609344

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '20954fe6c0e1'
down_revision: Union[str, Sequence[str], None] = '08920836af76'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table('operator_selections',
    sa.Column('device_id', sa.UUID(), nullable=False),
    sa.Column('operator_id', sa.UUID(), nullable=False),
    sa.Column('selected_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('company_id', sa.UUID(), nullable=False),
    sa.ForeignKeyConstraint(['company_id'], ['companies.id'], name=op.f('fk_operator_selections_company_id_companies'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['device_id'], ['operational_devices.id'], name=op.f('fk_operator_selections_device_id_operational_devices'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['operator_id'], ['users.id'], name=op.f('fk_operator_selections_operator_id_users'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('device_id', 'operator_id', name=op.f('pk_operator_selections'))
    )
    op.create_index(op.f('ix_operator_selections_company_id'), 'operator_selections', ['company_id'], unique=False)


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_index(op.f('ix_operator_selections_company_id'), table_name='operator_selections')
    op.drop_table('operator_selections')
