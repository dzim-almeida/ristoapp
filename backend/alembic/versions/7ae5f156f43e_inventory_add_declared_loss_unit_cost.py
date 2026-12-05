"""inventory: add declared loss unit cost (Inventory 39; dashboard decision 36)

A declared loss records the average cost per base unit of its item when declared. The losses
already recorded get the cost of the moment they were recorded: the average after the last ledger
line of the item written up to then (D3). No line, or no cost on it, leaves the loss without value.
The downgrade drops the column and nothing else.

Revision ID: 7ae5f156f43e
Revises: 76c98ea50f7d
Create Date: 2026-12-05 12:49:18.727834

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '7ae5f156f43e'
down_revision: Union[str, Sequence[str], None] = '76c98ea50f7d'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

# Also run by tests/modules/inventory/test_declared_losses_api.py (Inventory 39 · case 12)
BACKFILL = """
UPDATE stock_declared_losses AS loss
SET unit_cost = (
    SELECT line.average_cost_after
    FROM stock_movements AS line
    WHERE line.company_id = loss.company_id
      AND line.item_id = loss.item_id
      AND line.created_at <= loss.created_at
    ORDER BY line.entry_number DESC
    LIMIT 1
)
WHERE loss.unit_cost IS NULL
"""


def upgrade() -> None:
    op.add_column('stock_declared_losses', sa.Column('unit_cost', sa.Numeric(precision=20, scale=8), nullable=True))
    op.create_check_constraint(
        op.f('ck_stock_declared_losses_unit_cost_not_negative'),
        'stock_declared_losses',
        'unit_cost IS NULL OR unit_cost >= 0',
    )
    op.execute(BACKFILL)


def downgrade() -> None:
    # The check goes with its column
    op.drop_column('stock_declared_losses', 'unit_cost')
