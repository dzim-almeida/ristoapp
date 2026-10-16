"""inventory: drop valuation_method (ADR-001)

The stock is valued by the moving average only; the last purchase is information.

Revision ID: 931f7e0fb0e8
Revises: 405ad29d39af
Create Date: 2026-10-13 20:15:50.895519

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '931f7e0fb0e8'
down_revision: Union[str, Sequence[str], None] = '405ad29d39af'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.drop_constraint(op.f("ck_inventory_items_valuation_method_valid"), "inventory_items", type_="check")
    op.drop_column("inventory_items", "valuation_method")


def downgrade() -> None:
    # Every item comes back on the moving average (ADR-001 §7)
    op.add_column(
        "inventory_items",
        sa.Column("valuation_method", sa.String(20), nullable=False, server_default="moving_average"),
    )
    op.alter_column("inventory_items", "valuation_method", server_default=None)
    op.create_check_constraint(
        "valuation_method_valid", "inventory_items", "valuation_method IN ('moving_average', 'last_purchase')"
    )
