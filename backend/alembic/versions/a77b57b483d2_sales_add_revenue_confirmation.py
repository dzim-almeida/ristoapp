"""sales: add revenue confirmation (Sales 31 §6.6; decisions 234 to 237)

A file posting with some value and products without it becomes "to be confirmed": the count is filled
from the stored products before the check that ties it to the revenue. No revenue nor coverage changes.
The downgrade loses the confirmations.

Revision ID: a77b57b483d2
Revises: 142cf00e0f31
Create Date: 2026-12-31 12:09:13.690324

"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op


# revision identifiers, used by Alembic.
revision: str = 'a77b57b483d2'
down_revision: Union[str, Sequence[str], None] = '142cf00e0f31'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

_FK = 'fk_sale_postings_value_confirmed_by_users'
_MISSING_CHECK = 'ck_sale_postings_missing_value_valid'
_CONFIRMATION_CHECK = 'ck_sale_postings_value_confirmation_consistent'


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column('sale_postings', sa.Column('missing_value_products', sa.Integer(), server_default=sa.text('0'), nullable=False))
    op.add_column('sale_postings', sa.Column('value_confirmed_at', sa.DateTime(timezone=True), nullable=True))
    op.add_column('sale_postings', sa.Column('value_confirmed_by', sa.UUID(), nullable=True))
    op.add_column('sale_postings', sa.Column('value_confirmed_by_name', sa.String(length=150), nullable=True))
    op.create_foreign_key(op.f(_FK), 'sale_postings', 'users', ['value_confirmed_by'], ['id'], ondelete='RESTRICT')
    op.add_column('sale_product_links', sa.Column('sold_without_value', sa.Boolean(), server_default=sa.text('false'), nullable=False))
    op.execute(
        sa.text(
            "UPDATE sale_postings p SET missing_value_products = s.n "
            "FROM (SELECT posting_id, count(*) AS n FROM sale_posting_products WHERE revenue IS NULL "
            "GROUP BY posting_id) s "
            "WHERE s.posting_id = p.id AND p.source = 'file' AND p.total_revenue IS NOT NULL"
        )
    )
    op.create_check_constraint(
        op.f(_MISSING_CHECK),
        'sale_postings',
        "missing_value_products = 0 OR (missing_value_products > 0 AND source = 'file' AND total_revenue IS NOT NULL)",
    )
    op.create_check_constraint(
        op.f(_CONFIRMATION_CHECK),
        'sale_postings',
        "(value_confirmed_at IS NULL AND value_confirmed_by IS NULL AND value_confirmed_by_name IS NULL)"
        " OR (value_confirmed_at IS NOT NULL AND value_confirmed_by IS NOT NULL"
        " AND value_confirmed_by_name IS NOT NULL AND missing_value_products > 0)",
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_constraint(op.f(_CONFIRMATION_CHECK), 'sale_postings', type_='check')
    op.drop_constraint(op.f(_MISSING_CHECK), 'sale_postings', type_='check')
    op.drop_column('sale_product_links', 'sold_without_value')
    op.drop_constraint(op.f(_FK), 'sale_postings', type_='foreignkey')
    op.drop_column('sale_postings', 'value_confirmed_by_name')
    op.drop_column('sale_postings', 'value_confirmed_by')
    op.drop_column('sale_postings', 'value_confirmed_at')
    op.drop_column('sale_postings', 'missing_value_products')
