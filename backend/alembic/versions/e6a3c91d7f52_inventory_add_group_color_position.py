"""inventory: add group color position (Inventory 66)

Each common group keeps its place in the palette of the screens, never the color. The groups of today
take 1, 2, 3... by creation, company by company. Groups created by 097ca7dd5579 share one created_at (a
single transaction): among them the name decides, which was the order they were written in. The system
group stays null.

The downgrade drops the positions; a later upgrade may give others if some group was deleted meanwhile.

Revision ID: e6a3c91d7f52
Revises: 5d2b8e60f1a4
Create Date: 2026-12-27 14:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'e6a3c91d7f52'
down_revision: Union[str, Sequence[str], None] = '5d2b8e60f1a4'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("inventory_groups", sa.Column("color_position", sa.Integer(), nullable=True))
    op.execute(
        sa.text(
            "UPDATE inventory_groups g SET color_position = r.position"
            " FROM (SELECT id, row_number() OVER"
            " (PARTITION BY company_id ORDER BY created_at, normalized_name, id) AS position"
            " FROM inventory_groups WHERE NOT is_system) r"
            " WHERE g.id = r.id"
        )
    )
    op.create_check_constraint(
        "color_position_valid",
        "inventory_groups",
        "(is_system AND color_position IS NULL)"
        " OR (NOT is_system AND color_position IS NOT NULL AND color_position >= 1)",
    )
    op.create_unique_constraint(
        "uq_inventory_groups_company_color_position", "inventory_groups", ["company_id", "color_position"]
    )


def downgrade() -> None:
    op.drop_constraint("uq_inventory_groups_company_color_position", "inventory_groups", type_="unique")
    op.drop_constraint(op.f("ck_inventory_groups_color_position_valid"), "inventory_groups", type_="check")
    op.drop_column("inventory_groups", "color_position")
