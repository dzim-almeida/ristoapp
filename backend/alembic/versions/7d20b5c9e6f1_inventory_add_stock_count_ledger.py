"""inventory: add the date of the fact and the stock count ledger lines (Inventory 28)

effective_at on every ledger line (count decision 130), the four types and the origin of the
series, the label of an allocation and the last count of an item. Existing lines get their
created_at (a reversal, that of the line it reverses), with only the UPDATE guard switched off
inside this migration's transaction, as in 04a352bde6ae. The downgrade refuses to drop count or
label history.

Revision ID: 7d20b5c9e6f1
Revises: c41f7a0d9e28
Create Date: 2026-12-01 15:30:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '7d20b5c9e6f1'
down_revision: Union[str, Sequence[str], None] = 'c41f7a0d9e28'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


OLD_TYPES = (
    "'initial_balance', 'reversal', 'purchase', 'production_use', 'waste', 'stock_adjustment',"
    " 'production_output', 'sale_consumption'"
)
NEW_TYPES = OLD_TYPES + ", 'count_consumption', 'count_surplus', 'label_use', 'label_return'"

BACKFILL = """
ALTER TABLE stock_movements DISABLE TRIGGER stock_movements_no_update;

UPDATE stock_movements SET effective_at = created_at;

UPDATE stock_movements AS r SET effective_at = o.created_at
FROM stock_movements AS o WHERE o.id = r.reversal_of_id;

ALTER TABLE stock_movements ENABLE TRIGGER stock_movements_no_update;
"""


def upgrade() -> None:
    op.add_column("stock_movements", sa.Column("effective_at", sa.DateTime(timezone=True), nullable=True))
    op.execute(BACKFILL)
    op.alter_column("stock_movements", "effective_at", nullable=False, server_default=sa.text("now()"))
    op.create_index("ix_stock_movements_company_effective", "stock_movements", ["company_id", "effective_at"])

    op.drop_constraint(op.f("ck_stock_movements_movement_type_valid"), "stock_movements", type_="check")
    op.create_check_constraint("movement_type_valid", "stock_movements", f"movement_type IN ({NEW_TYPES})")
    op.drop_constraint(op.f("ck_stock_movements_origin_valid"), "stock_movements", type_="check")
    op.create_check_constraint(
        "origin_valid", "stock_movements", "origin IS NULL OR origin IN ('production', 'sales', 'stock_count')"
    )
    op.create_check_constraint(
        "count_types_have_count_origin",
        "stock_movements",
        "movement_type NOT IN ('count_consumption', 'count_surplus')"
        " OR (origin IS NOT NULL AND origin = 'stock_count')",
    )
    op.create_check_constraint(
        "count_origin_types",
        "stock_movements",
        "origin IS DISTINCT FROM 'stock_count' OR movement_type IN ('count_consumption', 'count_surplus', 'reversal')",
    )
    op.create_check_constraint(
        "count_line_signs",
        "stock_movements",
        "(movement_type <> 'count_consumption' OR quantity < 0) AND (movement_type <> 'count_surplus' OR quantity > 0)",
    )
    op.create_check_constraint(
        "label_line_signs",
        "stock_movements",
        "(movement_type <> 'label_use' OR quantity < 0) AND (movement_type <> 'label_return' OR quantity > 0)",
    )

    op.add_column("stock_lot_allocations", sa.Column("portion_id", sa.UUID(), nullable=True))
    op.create_foreign_key(
        op.f("fk_stock_lot_allocations_portion_id_stock_lot_portions"),
        "stock_lot_allocations",
        "stock_lot_portions",
        ["portion_id"],
        ["id"],
        ondelete="CASCADE",
    )
    op.create_index(
        "ix_stock_lot_allocations_portion",
        "stock_lot_allocations",
        ["portion_id"],
        postgresql_where=sa.text("portion_id IS NOT NULL"),
    )
    op.create_check_constraint("portion_with_lot", "stock_lot_allocations", "portion_id IS NULL OR lot_id IS NOT NULL")

    op.add_column("inventory_items", sa.Column("last_counted_at", sa.DateTime(timezone=True), nullable=True))


def downgrade() -> None:
    # The ledger never loses lines (AGENT.md §6.3): refuse while count or label history exists
    op.execute(
        """
        DO $$
        BEGIN
            IF EXISTS (
                SELECT 1 FROM stock_movements
                WHERE origin = 'stock_count'
                   OR movement_type IN ('count_consumption', 'count_surplus', 'label_use', 'label_return')
            ) THEN
                RAISE EXCEPTION 'stock_movements has count or label lines: the downgrade would erase ledger history';
            END IF;
        END
        $$;
        """
    )
    op.drop_column("inventory_items", "last_counted_at")
    op.drop_constraint(op.f("ck_stock_lot_allocations_portion_with_lot"), "stock_lot_allocations", type_="check")
    op.drop_index("ix_stock_lot_allocations_portion", table_name="stock_lot_allocations")
    op.drop_column("stock_lot_allocations", "portion_id")
    for name in ("label_line_signs", "count_line_signs", "count_origin_types", "count_types_have_count_origin"):
        op.drop_constraint(op.f(f"ck_stock_movements_{name}"), "stock_movements", type_="check")
    op.drop_constraint(op.f("ck_stock_movements_origin_valid"), "stock_movements", type_="check")
    op.create_check_constraint("origin_valid", "stock_movements", "origin IS NULL OR origin IN ('production', 'sales')")
    op.drop_constraint(op.f("ck_stock_movements_movement_type_valid"), "stock_movements", type_="check")
    op.create_check_constraint("movement_type_valid", "stock_movements", f"movement_type IN ({OLD_TYPES})")
    op.drop_index("ix_stock_movements_company_effective", table_name="stock_movements")
    op.drop_column("stock_movements", "effective_at")
