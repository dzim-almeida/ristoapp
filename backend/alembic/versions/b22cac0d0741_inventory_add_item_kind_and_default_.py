"""inventory: add item kind and default correction factor (tech-spec decisions 3 and 35)

Every existing item is a raw item with FC 1.00.

Revision ID: b22cac0d0741
Revises: 04a352bde6ae
Create Date: 2026-10-22 19:03:55.516530

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'b22cac0d0741'
down_revision: Union[str, Sequence[str], None] = '04a352bde6ae'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # The defaults stay in the database: they fill the existing rows (Inventory 11 §6.1)
    op.add_column(
        "inventory_items",
        sa.Column("kind", sa.String(length=20), server_default=sa.text("'raw'"), nullable=False),
    )
    op.create_check_constraint("kind_valid", "inventory_items", "kind IN ('raw', 'semi_prepared')")
    op.add_column(
        "inventory_items",
        sa.Column(
            "correction_factor", sa.Numeric(precision=4, scale=2), server_default=sa.text("1.00"), nullable=False
        ),
    )
    op.create_check_constraint("correction_factor_min", "inventory_items", "correction_factor >= 1")


def downgrade() -> None:
    # op.f: the full name must not get the naming convention prefix again
    op.drop_constraint(op.f("ck_inventory_items_correction_factor_min"), "inventory_items", type_="check")
    op.drop_column("inventory_items", "correction_factor")
    op.drop_constraint(op.f("ck_inventory_items_kind_valid"), "inventory_items", type_="check")
    op.drop_column("inventory_items", "kind")
