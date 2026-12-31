"""sales: create closed days (Sales 26 §6.1; decision 212)

Only the new table and its indexes; no existing data changes.

Revision ID: 1634bed524c8
Revises: d953578246e2
Create Date: 2026-12-30 23:21:41.194898

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '1634bed524c8'
down_revision: Union[str, Sequence[str], None] = 'd953578246e2'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table('sale_closed_days',
    sa.Column('day', sa.Date(), nullable=False),
    sa.Column('created_by_name', sa.String(length=150), nullable=False),
    sa.Column('removed_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('removed_by', sa.UUID(), nullable=True),
    sa.Column('removed_by_name', sa.String(length=150), nullable=True),
    sa.Column('id', sa.UUID(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('company_id', sa.UUID(), nullable=False),
    sa.Column('created_by', sa.UUID(), nullable=False),
    sa.CheckConstraint('(removed_at IS NULL) = (removed_by IS NULL) AND (removed_at IS NULL) = (removed_by_name IS NULL)', name=op.f('ck_sale_closed_days_removed_triple')),
    sa.ForeignKeyConstraint(['company_id'], ['companies.id'], name=op.f('fk_sale_closed_days_company_id_companies'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['created_by'], ['users.id'], name=op.f('fk_sale_closed_days_created_by_users'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['removed_by'], ['users.id'], name=op.f('fk_sale_closed_days_removed_by_users'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_sale_closed_days'))
    )
    op.create_index(op.f('ix_sale_closed_days_company_id'), 'sale_closed_days', ['company_id'], unique=False)
    op.create_index('uq_sale_closed_days_company_day', 'sale_closed_days', ['company_id', 'day'], unique=True, postgresql_where=sa.text('removed_at IS NULL'))


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_index('uq_sale_closed_days_company_day', table_name='sale_closed_days', postgresql_where=sa.text('removed_at IS NULL'))
    op.drop_index(op.f('ix_sale_closed_days_company_id'), table_name='sale_closed_days')
    op.drop_table('sale_closed_days')
