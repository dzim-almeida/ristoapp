"""inventory: add the cost adjustment ledger line (Inventory 60)

A line with quantity zero that sets the average cost by hand: `quantity_not_zero` lets it through,
`movement_type_valid` gets the type and `cost_adjustment_shape` pins what the line holds. No line
is changed. The downgrade refuses while a cost adjustment exists: dropping it would break the ledger.

Revision ID: e3a91c5d7b20
Revises: 7d6ec646cf40
Create Date: 2026-12-22 10:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'e3a91c5d7b20'
down_revision: Union[str, Sequence[str], None] = '7d6ec646cf40'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


OLD_TYPES = (
    "'initial_balance', 'reversal', 'purchase', 'production_use', 'waste', 'stock_adjustment',"
    " 'production_output', 'sale_consumption', 'count_consumption', 'count_surplus', 'label_use', 'label_return'"
)
NEW_TYPES = OLD_TYPES + ", 'cost_adjustment'"

SHAPE = (
    "movement_type <> 'cost_adjustment' OR ("
    "quantity = 0 AND input_quantity = 0 AND total_value IS NOT NULL AND unit_cost IS NOT NULL"
    " AND average_cost_after IS NOT NULL AND average_cost_after = unit_cost"
    " AND reason IS NOT NULL AND origin IS NULL AND reversal_of_id IS NULL)"
)


def upgrade() -> None:
    op.drop_constraint(op.f("ck_stock_movements_movement_type_valid"), "stock_movements", type_="check")
    op.create_check_constraint("movement_type_valid", "stock_movements", f"movement_type IN ({NEW_TYPES})")
    op.drop_constraint(op.f("ck_stock_movements_quantity_not_zero"), "stock_movements", type_="check")
    op.create_check_constraint(
        "quantity_not_zero", "stock_movements", "quantity <> 0 OR movement_type = 'cost_adjustment'"
    )
    op.create_check_constraint("cost_adjustment_shape", "stock_movements", SHAPE)


def downgrade() -> None:
    adjusted = op.get_bind().scalar(
        sa.text("SELECT EXISTS (SELECT 1 FROM stock_movements WHERE movement_type = 'cost_adjustment')")
    )
    if adjusted:
        raise RuntimeError(
            "stock_movements holds cost_adjustment lines: dropping them would break the ledger, so this"
            " downgrade is refused"
        )
    op.drop_constraint(op.f("ck_stock_movements_cost_adjustment_shape"), "stock_movements", type_="check")
    op.drop_constraint(op.f("ck_stock_movements_quantity_not_zero"), "stock_movements", type_="check")
    op.create_check_constraint("quantity_not_zero", "stock_movements", "quantity <> 0")
    op.drop_constraint(op.f("ck_stock_movements_movement_type_valid"), "stock_movements", type_="check")
    op.create_check_constraint("movement_type_valid", "stock_movements", f"movement_type IN ({OLD_TYPES})")
