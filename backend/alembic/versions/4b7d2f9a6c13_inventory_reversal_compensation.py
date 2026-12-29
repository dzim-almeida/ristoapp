"""inventory: link a cost adjustment to the reversal it compensates (Transactions 25)

A reversal made after a cost adjustment writes one more line with the difference between the ledger and
the stock value. `compensates_id` points to that reversal, once; `cost_adjustment_shape` lets only this
line have no cost (the reversal may leave the item without balance and without cost). No line is changed.
The downgrade refuses while a compensation exists: dropping the link would turn it into a cost set by hand.

Revision ID: 4b7d2f9a6c13
Revises: e3a91c5d7b20
Create Date: 2026-12-23 14:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '4b7d2f9a6c13'
down_revision: Union[str, Sequence[str], None] = 'e3a91c5d7b20'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


OLD_SHAPE = (
    "movement_type <> 'cost_adjustment' OR ("
    "quantity = 0 AND input_quantity = 0 AND total_value IS NOT NULL AND unit_cost IS NOT NULL"
    " AND average_cost_after IS NOT NULL AND average_cost_after = unit_cost"
    " AND reason IS NOT NULL AND origin IS NULL AND reversal_of_id IS NULL)"
)
NEW_SHAPE = (
    "movement_type <> 'cost_adjustment' OR ("
    "quantity = 0 AND input_quantity = 0 AND total_value IS NOT NULL"
    " AND unit_cost IS NOT DISTINCT FROM average_cost_after"
    " AND (compensates_id IS NOT NULL OR unit_cost IS NOT NULL)"
    " AND reason IS NOT NULL AND origin IS NULL AND reversal_of_id IS NULL)"
)


def upgrade() -> None:
    op.add_column("stock_movements", sa.Column("compensates_id", sa.UUID(), nullable=True))
    op.create_foreign_key(
        op.f("fk_stock_movements_compensates_id_stock_movements"),
        "stock_movements", "stock_movements", ["compensates_id"], ["id"],
    )
    op.create_index(
        "uq_stock_movements_compensates_id", "stock_movements", ["compensates_id"], unique=True,
        postgresql_where=sa.text("compensates_id IS NOT NULL"),
    )
    op.drop_constraint(op.f("ck_stock_movements_cost_adjustment_shape"), "stock_movements", type_="check")
    op.create_check_constraint("cost_adjustment_shape", "stock_movements", NEW_SHAPE)
    op.create_check_constraint(
        "compensates_only_cost_adjustment", "stock_movements",
        "compensates_id IS NULL OR movement_type = 'cost_adjustment'",
    )


def downgrade() -> None:
    compensated = op.get_bind().scalar(
        sa.text("SELECT EXISTS (SELECT 1 FROM stock_movements WHERE compensates_id IS NOT NULL)")
    )
    if compensated:
        raise RuntimeError(
            "stock_movements holds compensations of reversals: without the link they would read as costs"
            " set by hand, so this downgrade is refused"
        )
    op.drop_constraint(op.f("ck_stock_movements_compensates_only_cost_adjustment"), "stock_movements", type_="check")
    op.drop_constraint(op.f("ck_stock_movements_cost_adjustment_shape"), "stock_movements", type_="check")
    op.create_check_constraint("cost_adjustment_shape", "stock_movements", OLD_SHAPE)
    op.drop_index("uq_stock_movements_compensates_id", table_name="stock_movements")
    op.drop_constraint(
        op.f("fk_stock_movements_compensates_id_stock_movements"), "stock_movements", type_="foreignkey"
    )
    op.drop_column("stock_movements", "compensates_id")
