"""inventory: add production ledger lines (Transactions 11; production decisions 23 and 24)

New type production_output and the origin and reference of lines written for a production
order. Existing lines are manual: the new columns stay null. The downgrade refuses to drop
production history (D7).

Revision ID: b5841d7828da
Revises: ac82920afc5f
Create Date: 2026-10-29 20:27:23.687529

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'b5841d7828da'
down_revision: Union[str, Sequence[str], None] = 'ac82920afc5f'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


OLD_TYPES = "'initial_balance', 'reversal', 'purchase', 'production_use', 'waste', 'stock_adjustment'"
NEW_TYPES = OLD_TYPES + ", 'production_output'"


def upgrade() -> None:
    op.drop_constraint(op.f("ck_stock_movements_movement_type_valid"), "stock_movements", type_="check")
    op.create_check_constraint("movement_type_valid", "stock_movements", f"movement_type IN ({NEW_TYPES})")
    op.add_column("stock_movements", sa.Column("origin", sa.String(length=20), nullable=True))
    op.add_column("stock_movements", sa.Column("reference_id", sa.UUID(), nullable=True))
    op.add_column("stock_movements", sa.Column("reference_code", sa.String(length=30), nullable=True))
    op.create_check_constraint("origin_valid", "stock_movements", "origin IS NULL OR origin IN ('production')")
    op.create_check_constraint(
        "origin_with_reference",
        "stock_movements",
        "(origin IS NULL) = (reference_id IS NULL) AND (origin IS NULL) = (reference_code IS NULL)",
    )
    op.create_check_constraint(
        "output_has_origin", "stock_movements", "movement_type <> 'production_output' OR origin IS NOT NULL"
    )
    op.create_index(
        "ix_stock_movements_company_reference",
        "stock_movements",
        ["company_id", "reference_id"],
        unique=False,
        postgresql_where=sa.text("reference_id IS NOT NULL"),
    )


def downgrade() -> None:
    # The ledger never loses lines (AGENT.md §6.3): refuse while production history exists
    op.execute(
        """
        DO $$
        BEGIN
            IF EXISTS (
                SELECT 1 FROM stock_movements
                WHERE origin IS NOT NULL OR movement_type = 'production_output'
            ) THEN
                RAISE EXCEPTION 'stock_movements has production lines: the downgrade would erase ledger history';
            END IF;
        END
        $$;
        """
    )
    op.drop_index(
        "ix_stock_movements_company_reference",
        table_name="stock_movements",
        postgresql_where=sa.text("reference_id IS NOT NULL"),
    )
    op.drop_constraint(op.f("ck_stock_movements_output_has_origin"), "stock_movements", type_="check")
    op.drop_constraint(op.f("ck_stock_movements_origin_with_reference"), "stock_movements", type_="check")
    op.drop_constraint(op.f("ck_stock_movements_origin_valid"), "stock_movements", type_="check")
    op.drop_column("stock_movements", "reference_code")
    op.drop_column("stock_movements", "reference_id")
    op.drop_column("stock_movements", "origin")
    op.drop_constraint(op.f("ck_stock_movements_movement_type_valid"), "stock_movements", type_="check")
    op.create_check_constraint("movement_type_valid", "stock_movements", f"movement_type IN ({OLD_TYPES})")
