"""inventory: add sale ledger lines (Transactions 16; sales decisions 5 and 8)

New type sale_consumption and origin sales on the ledger, with two checks that tie them
together. Reservations and lots keep accepting only production. The downgrade refuses to
drop sale history (D7).

Revision ID: 3c7a91d4e5b2
Revises: 20954fe6c0e1
Create Date: 2026-11-19 11:40:00.000000

"""
from typing import Sequence, Union

from alembic import op


# revision identifiers, used by Alembic.
revision: str = '3c7a91d4e5b2'
down_revision: Union[str, Sequence[str], None] = '20954fe6c0e1'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


OLD_TYPES = (
    "'initial_balance', 'reversal', 'purchase', 'production_use', 'waste', 'stock_adjustment',"
    " 'production_output'"
)
NEW_TYPES = OLD_TYPES + ", 'sale_consumption'"


def upgrade() -> None:
    op.drop_constraint(op.f("ck_stock_movements_movement_type_valid"), "stock_movements", type_="check")
    op.create_check_constraint("movement_type_valid", "stock_movements", f"movement_type IN ({NEW_TYPES})")
    op.drop_constraint(op.f("ck_stock_movements_origin_valid"), "stock_movements", type_="check")
    op.create_check_constraint(
        "origin_valid", "stock_movements", "origin IS NULL OR origin IN ('production', 'sales')"
    )
    op.create_check_constraint(
        "sale_consumption_has_sales_origin",
        "stock_movements",
        "movement_type <> 'sale_consumption' OR (origin IS NOT NULL AND origin = 'sales')",
    )
    op.create_check_constraint(
        "sales_origin_types",
        "stock_movements",
        "origin IS DISTINCT FROM 'sales' OR movement_type IN ('sale_consumption', 'reversal')",
    )


def downgrade() -> None:
    # The ledger never loses lines (AGENT.md §6.3): refuse while sale history exists
    op.execute(
        """
        DO $$
        BEGIN
            IF EXISTS (
                SELECT 1 FROM stock_movements
                WHERE origin = 'sales' OR movement_type = 'sale_consumption'
            ) THEN
                RAISE EXCEPTION 'stock_movements has sale lines: the downgrade would erase ledger history';
            END IF;
        END
        $$;
        """
    )
    op.drop_constraint(op.f("ck_stock_movements_sales_origin_types"), "stock_movements", type_="check")
    op.drop_constraint(op.f("ck_stock_movements_sale_consumption_has_sales_origin"), "stock_movements", type_="check")
    op.drop_constraint(op.f("ck_stock_movements_origin_valid"), "stock_movements", type_="check")
    op.create_check_constraint("origin_valid", "stock_movements", "origin IS NULL OR origin IN ('production')")
    op.drop_constraint(op.f("ck_stock_movements_movement_type_valid"), "stock_movements", type_="check")
    op.create_check_constraint("movement_type_valid", "stock_movements", f"movement_type IN ({OLD_TYPES})")
