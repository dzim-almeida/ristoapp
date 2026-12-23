"""inventory: replace an item to change its unit of measure (Inventory 62)

`inventory_item_replacements` keeps the exact ratio of each change of unit, append-only, and
`inventory_items.replaced_by_id` locks the old item: a check keeps it inactive and without SKU, and a
trigger refuses any new ledger line of it. `unit_change` is the line that carries the stock from one
item to the other, and `unit_change` also becomes a source of a supplier price. No row is changed.

The downgrade refuses while there is a change of unit: the old items would come back to life.

Revision ID: 9c1e5a7f3b28
Revises: 4b7d2f9a6c13
Create Date: 2026-12-23 15:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '9c1e5a7f3b28'
down_revision: Union[str, Sequence[str], None] = '4b7d2f9a6c13'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


OLD_TYPES = (
    "'initial_balance', 'reversal', 'purchase', 'production_use', 'waste', 'stock_adjustment',"
    " 'production_output', 'sale_consumption', 'count_consumption', 'count_surplus', 'label_use', 'label_return',"
    " 'cost_adjustment'"
)
NEW_TYPES = OLD_TYPES + ", 'unit_change'"

OLD_SOURCES = "'manual', 'entry', 'reversal', 'base_unit_change'"
NEW_SOURCES = "'manual', 'entry', 'reversal', 'unit_change', 'base_unit_change'"

SHAPE = (
    "movement_type <> 'unit_change' OR ("
    "total_value IS NOT NULL AND unit_cost IS NOT NULL AND reason IS NOT NULL AND package_id IS NULL"
    " AND origin IS NULL AND reversal_of_id IS NULL AND compensates_id IS NULL)"
)

REFUSE_REPLACED_ITEM = """
CREATE FUNCTION stock_movements_refuse_replaced_item() RETURNS trigger
LANGUAGE plpgsql AS $$
BEGIN
  IF EXISTS (SELECT 1 FROM inventory_items WHERE id = NEW.item_id AND replaced_by_id IS NOT NULL) THEN
    RAISE EXCEPTION 'item % was replaced: it takes no more ledger lines', NEW.item_id;
  END IF;
  RETURN NEW;
END
$$;
"""


def _set_types(types: str, sources: str) -> None:
    op.drop_constraint(op.f("ck_stock_movements_movement_type_valid"), "stock_movements", type_="check")
    op.create_check_constraint("movement_type_valid", "stock_movements", f"movement_type IN ({types})")
    op.drop_constraint(op.f("ck_supplier_items_price_source_valid"), "supplier_items", type_="check")
    op.create_check_constraint(
        "price_source_valid", "supplier_items", f"price_source IS NULL OR price_source IN ({sources})"
    )
    op.drop_constraint(op.f("ck_supplier_price_history_source_valid"), "supplier_price_history", type_="check")
    op.create_check_constraint("source_valid", "supplier_price_history", f"source IN ({sources})")


def upgrade() -> None:
    op.add_column("inventory_items", sa.Column("replaced_by_id", sa.UUID(), nullable=True))
    op.create_foreign_key(
        op.f("fk_inventory_items_replaced_by_id_inventory_items"),
        "inventory_items", "inventory_items", ["replaced_by_id"], ["id"],
    )
    op.create_check_constraint(
        "replaced_is_locked", "inventory_items",
        "replaced_by_id IS NULL OR (NOT is_active AND sku IS NULL AND normalized_sku IS NULL AND kind = 'raw')",
    )
    op.create_table(
        "inventory_item_replacements",
        sa.Column("old_item_id", sa.UUID(), nullable=False),
        sa.Column("new_item_id", sa.UUID(), nullable=False),
        sa.Column("old_name", sa.String(length=120), nullable=False),
        sa.Column("old_base_unit", sa.String(length=2), nullable=False),
        sa.Column("new_base_unit", sa.String(length=2), nullable=False),
        sa.Column("old_quantity", sa.Numeric(precision=20, scale=4), nullable=False),
        sa.Column("new_quantity", sa.Numeric(precision=20, scale=4), nullable=False),
        sa.Column("from_balance", sa.Boolean(), nullable=False),
        sa.Column("transferred_value", sa.Numeric(precision=14, scale=2), nullable=False),
        sa.Column("review_token", sa.String(length=64), nullable=False),
        sa.Column("actor_name", sa.String(length=150), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("id", sa.UUID(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("company_id", sa.UUID(), nullable=False),
        sa.Column("created_by", sa.UUID(), nullable=False),
        sa.CheckConstraint("old_item_id <> new_item_id", name=op.f("ck_inventory_item_replacements_two_items")),
        sa.CheckConstraint(
            "old_base_unit IN ('g', 'ml', 'un') AND new_base_unit IN ('g', 'ml', 'un')"
            " AND old_base_unit <> new_base_unit",
            name=op.f("ck_inventory_item_replacements_base_units_valid"),
        ),
        sa.CheckConstraint(
            "old_quantity > 0 AND new_quantity > 0", name=op.f("ck_inventory_item_replacements_quantities_positive")
        ),
        sa.CheckConstraint("transferred_value >= 0", name=op.f("ck_inventory_item_replacements_value_not_negative")),
        sa.ForeignKeyConstraint(
            ["company_id", "old_item_id"], ["inventory_items.company_id", "inventory_items.id"],
            name="fk_item_replacements_old_item", ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["company_id", "new_item_id"], ["inventory_items.company_id", "inventory_items.id"],
            name="fk_item_replacements_new_item", ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["company_id"], ["companies.id"], name=op.f("fk_inventory_item_replacements_company_id_companies"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["created_by"], ["users.id"], name=op.f("fk_inventory_item_replacements_created_by_users"),
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_inventory_item_replacements")),
        sa.UniqueConstraint("old_item_id", name="uq_item_replacements_old_item"),
        sa.UniqueConstraint("new_item_id", name="uq_item_replacements_new_item"),
        sa.UniqueConstraint("company_id", "review_token", name="uq_item_replacements_company_token"),
    )  # fmt: skip
    op.create_index(
        op.f("ix_inventory_item_replacements_company_id"), "inventory_item_replacements", ["company_id"]
    )
    # Written by hand: autogenerate sees no trigger. inventory_block_mutation() comes from Inventory 01
    op.execute(
        "CREATE TRIGGER inventory_item_replacements_no_update BEFORE UPDATE ON inventory_item_replacements "
        "FOR EACH ROW EXECUTE FUNCTION inventory_block_mutation()"
    )
    op.execute(
        "CREATE TRIGGER inventory_item_replacements_no_truncate BEFORE TRUNCATE ON inventory_item_replacements "
        "FOR EACH STATEMENT EXECUTE FUNCTION inventory_block_mutation()"
    )
    _set_types(NEW_TYPES, NEW_SOURCES)
    op.create_check_constraint("unit_change_shape", "stock_movements", SHAPE)
    op.execute(REFUSE_REPLACED_ITEM)
    op.execute(
        "CREATE TRIGGER stock_movements_refuse_replaced_item BEFORE INSERT ON stock_movements "
        "FOR EACH ROW EXECUTE FUNCTION stock_movements_refuse_replaced_item()"
    )


def downgrade() -> None:
    if op.get_bind().scalar(sa.text("SELECT EXISTS (SELECT 1 FROM inventory_item_replacements)")):
        raise RuntimeError(
            "there are items whose unit of measure was changed: without the link the old ones would come back"
            " to use, so this downgrade is refused"
        )
    op.execute("DROP TRIGGER stock_movements_refuse_replaced_item ON stock_movements")
    op.execute("DROP FUNCTION stock_movements_refuse_replaced_item()")
    op.drop_constraint(op.f("ck_stock_movements_unit_change_shape"), "stock_movements", type_="check")
    _set_types(OLD_TYPES, OLD_SOURCES)
    op.drop_index(op.f("ix_inventory_item_replacements_company_id"), table_name="inventory_item_replacements")
    op.drop_table("inventory_item_replacements")
    op.drop_constraint(op.f("ck_inventory_items_replaced_is_locked"), "inventory_items", type_="check")
    op.drop_constraint(
        op.f("fk_inventory_items_replaced_by_id_inventory_items"), "inventory_items", type_="foreignkey"
    )
    op.drop_column("inventory_items", "replaced_by_id")
