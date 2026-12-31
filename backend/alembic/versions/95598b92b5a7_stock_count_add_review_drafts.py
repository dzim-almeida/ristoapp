"""stock_count: add review drafts

Revision ID: 95598b92b5a7
Revises: d953578246e2
Create Date: 2026-12-31 12:39:14.145712

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = '95598b92b5a7'
down_revision: Union[str, Sequence[str], None] = 'd953578246e2'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table('stock_count_review_drafts',
    sa.Column('execution_id', sa.UUID(), nullable=False),
    sa.Column('version', sa.Integer(), nullable=False),
    sa.Column('body', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
    sa.Column('updated_by', sa.UUID(), nullable=False),
    sa.Column('updated_by_name', sa.String(length=150), nullable=False),
    sa.Column('id', sa.UUID(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('company_id', sa.UUID(), nullable=False),
    sa.CheckConstraint('version >= 1', name=op.f('ck_stock_count_review_drafts_version_positive')),
    sa.ForeignKeyConstraint(['company_id'], ['companies.id'], name=op.f('fk_stock_count_review_drafts_company_id_companies'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['execution_id'], ['stock_count_executions.id'], name=op.f('fk_stock_count_review_drafts_execution_id_stock_count_executions'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['updated_by'], ['users.id'], name=op.f('fk_stock_count_review_drafts_updated_by_users'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_stock_count_review_drafts')),
    sa.UniqueConstraint('execution_id', name=op.f('uq_stock_count_review_drafts_execution_id'))
    )
    op.create_index(op.f('ix_stock_count_review_drafts_company_id'), 'stock_count_review_drafts', ['company_id'], unique=False)


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_index(op.f('ix_stock_count_review_drafts_company_id'), table_name='stock_count_review_drafts')
    op.drop_table('stock_count_review_drafts')
