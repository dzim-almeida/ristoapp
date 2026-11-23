"""sales: create settings (Sales 09; sales decision 30)

The posting rhythm per company; the row is born on the first update. Configuration, not
history: the downgrade drops it.

Revision ID: 6eefddedecbd
Revises: d6fb03f96507
Create Date: 2026-11-19 17:13:42.230326

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '6eefddedecbd'
down_revision: Union[str, Sequence[str], None] = 'd6fb03f96507'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table('sales_settings',
    sa.Column('rhythm', sa.String(length=10), server_default=sa.text("'weekly'"), nullable=False),
    sa.Column('updated_by', sa.UUID(), nullable=True),
    sa.Column('id', sa.UUID(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('company_id', sa.UUID(), nullable=False),
    sa.CheckConstraint("rhythm IN ('daily', 'weekly', 'monthly')", name=op.f('ck_sales_settings_rhythm_valid')),
    sa.ForeignKeyConstraint(['company_id'], ['companies.id'], name=op.f('fk_sales_settings_company_id_companies'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['updated_by'], ['users.id'], name=op.f('fk_sales_settings_updated_by_users'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_sales_settings')),
    sa.UniqueConstraint('company_id', name='uq_sales_settings_company')
    )
    op.create_index(op.f('ix_sales_settings_company_id'), 'sales_settings', ['company_id'], unique=False)


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_index(op.f('ix_sales_settings_company_id'), table_name='sales_settings')
    op.drop_table('sales_settings')
