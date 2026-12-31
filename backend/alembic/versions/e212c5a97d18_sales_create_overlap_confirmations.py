"""sales: create overlap confirmations (Sales 27 §6.1; decision 217)

Only the new table and its indexes; no existing data changes.

Revision ID: e212c5a97d18
Revises: 1634bed524c8
Create Date: 2026-12-30 23:30:18.129013

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'e212c5a97d18'
down_revision: Union[str, Sequence[str], None] = '1634bed524c8'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table('sale_overlap_confirmations',
    sa.Column('posting_a_id', sa.UUID(), nullable=False),
    sa.Column('posting_b_id', sa.UUID(), nullable=False),
    sa.Column('created_by_name', sa.String(length=150), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('id', sa.UUID(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('company_id', sa.UUID(), nullable=False),
    sa.Column('created_by', sa.UUID(), nullable=False),
    sa.CheckConstraint('posting_a_id < posting_b_id', name=op.f('ck_sale_overlap_confirmations_pair_ordered')),
    sa.ForeignKeyConstraint(['company_id'], ['companies.id'], name=op.f('fk_sale_overlap_confirmations_company_id_companies'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['created_by'], ['users.id'], name=op.f('fk_sale_overlap_confirmations_created_by_users'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['posting_a_id'], ['sale_postings.id'], name=op.f('fk_sale_overlap_confirmations_posting_a_id_sale_postings'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['posting_b_id'], ['sale_postings.id'], name=op.f('fk_sale_overlap_confirmations_posting_b_id_sale_postings'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_sale_overlap_confirmations')),
    sa.UniqueConstraint('posting_a_id', 'posting_b_id', name='uq_sale_overlap_confirmations_pair')
    )
    op.create_index(op.f('ix_sale_overlap_confirmations_company_id'), 'sale_overlap_confirmations', ['company_id'], unique=False)
    op.create_index('ix_sale_overlap_confirmations_posting_b', 'sale_overlap_confirmations', ['posting_b_id'], unique=False)


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_index('ix_sale_overlap_confirmations_posting_b', table_name='sale_overlap_confirmations')
    op.drop_index(op.f('ix_sale_overlap_confirmations_company_id'), table_name='sale_overlap_confirmations')
    op.drop_table('sale_overlap_confirmations')
