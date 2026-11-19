"""sales: add posting file hash unique (Sales 06; sales decision 23)

The same file is posted once while its posting is confirmed, also on a double click. A reversed
posting leaves the index, so the file may be posted again.

Revision ID: d6fb03f96507
Revises: 0b151c41e5ca
Create Date: 2026-11-19 16:52:54.168185

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'd6fb03f96507'
down_revision: Union[str, Sequence[str], None] = '0b151c41e5ca'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_index('uq_sale_postings_company_file_hash', 'sale_postings', ['company_id', 'file_hash'], unique=True, postgresql_where=sa.text("status = 'confirmed' AND file_hash IS NOT NULL"))


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_index('uq_sale_postings_company_file_hash', table_name='sale_postings', postgresql_where=sa.text("status = 'confirmed' AND file_hash IS NOT NULL"))
