"""Every column that points to an item, and what the change of its unit does with it (Inventory 62 §10,
case 19; unit agreement, decision 33)."""

from sqlalchemy import Table

import src.main  # noqa: F401 (registers every model)
from src.core.database.base import Base

# Passes to the new item while it is in use, by the module that owns the table (its replacement handler)
REPLACED = {
    "recipe_items.inventory_item_id",  # Tech-spec 23: active and inactive recipes
    "purchase_items.item_id",  # Purchasing 20: open lines
    "purchase_list_items.item_id",
    "production_order_items.item_id",  # Production 26: open orders
    "stock_count_group_items.item_id",  # Stock-Count 44
    "stock_count_items.item_id",  # not measured yet, in an open count
    "supplier_items.item_id",  # Inventory 62: copied to the new item, the old links stay
}

# The change is refused while the row exists (sales decision of Sales 22)
REFUSED = {"sale_product_links.item_id"}

# Stays with the old item: it is what happened there, or it only points to a semi-prepared item, whose unit
# is never changed this way (decision 28)
HISTORY = {
    "stock_movements.item_id",
    "inventory_item_packages.item_id",  # registered again by the person (decision 30)
    "supplier_price_history.item_id",
    "stock_declared_losses.item_id",
    "stock_count_closing_items.item_id",
    "sale_posting_products.item_id",
    "sale_posting_lines.item_id",
    "inventory_items.replaced_by_id",
    "inventory_item_replacements.old_item_id",
    "inventory_item_replacements.new_item_id",
    # Semi-prepared only
    "recipes.inventory_item_id",
    "production_orders.output_item_id",
    "stock_lots.item_id",
    "stock_label_uses.item_id",
}

INSTRUCTION = (
    "A new column points to inventory_items. Decide what the change of the unit of an item does with it: if"
    " the row is still in use, move it in the replacement handler of the module (and take"
    " hold_item_references first wherever it is written), and list it in REPLACED; if the change has to wait"
    " for it, block it in the plan of the handler and list it in REFUSED; if it is history, list it in HISTORY."
)


def _item_columns() -> set[str]:
    items: Table = Base.metadata.tables["inventory_items"]
    return {
        f"{table.name}.{element.parent.name}"
        for table in Base.metadata.tables.values()
        for constraint in table.foreign_key_constraints
        for element in constraint.elements
        if element.column is items.c.id
    }


def test_every_reference_to_an_item_is_classified():
    found = _item_columns()
    listed = REPLACED | REFUSED | HISTORY
    assert found - listed == set(), INSTRUCTION
    assert listed - found == set(), "a column listed here no longer points to inventory_items"
    assert len(listed) == len(REPLACED) + len(REFUSED) + len(HISTORY), "a column has one classification"
