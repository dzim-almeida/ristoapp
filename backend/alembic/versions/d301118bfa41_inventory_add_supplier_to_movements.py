"""inventory: add supplier to movements

Revision ID: d301118bfa41
Revises: 5f6c02bbb7de
Create Date: 2026-12-18 17:13:27.683519

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'd301118bfa41'
down_revision: Union[str, Sequence[str], None] = '5f6c02bbb7de'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    # No UPDATE on the ledger (a trigger refuses it): the new column starts null in every line
    op.add_column('stock_movements', sa.Column('supplier_id', sa.UUID(), nullable=True))
    op.create_foreign_key('fk_stock_movements_supplier_suppliers', 'stock_movements', 'suppliers', ['company_id', 'supplier_id'], ['company_id', 'id'], ondelete='RESTRICT')
    op.create_check_constraint('supplier_only_on_purchase', 'stock_movements', "supplier_id IS NULL OR movement_type = 'purchase'")
    op.drop_constraint(op.f('ck_stock_movements_origin_valid'), 'stock_movements', type_='check')
    op.create_check_constraint(
        'origin_valid', 'stock_movements', "origin IS NULL OR origin IN ('production', 'sales', 'stock_count', 'purchasing')"
    )
    op.create_check_constraint(
        'purchasing_origin_types', 'stock_movements', "origin IS DISTINCT FROM 'purchasing' OR movement_type IN ('purchase', 'reversal')"
    )


def downgrade() -> None:
    """Downgrade schema."""
    # Fails when a purchasing line exists: there is no way down without losing the link to its order
    op.drop_constraint(op.f('ck_stock_movements_purchasing_origin_types'), 'stock_movements', type_='check')
    op.drop_constraint(op.f('ck_stock_movements_origin_valid'), 'stock_movements', type_='check')
    op.create_check_constraint('origin_valid', 'stock_movements', "origin IS NULL OR origin IN ('production', 'sales', 'stock_count')")
    op.drop_constraint(op.f('ck_stock_movements_supplier_only_on_purchase'), 'stock_movements', type_='check')
    op.drop_constraint('fk_stock_movements_supplier_suppliers', 'stock_movements', type_='foreignkey')
    op.drop_column('stock_movements', 'supplier_id')
