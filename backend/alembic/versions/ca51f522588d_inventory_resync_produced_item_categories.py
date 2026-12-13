"""inventory: resync produced item categories (Tech-spec 20 §6.2.2; groups decision 10)

Data only, idempotent: every produced item takes the stock category named after its sub-recipe's
category (created when missing), linked to the system group "Produção"; "Semi-preparados" goes when
left without items. Fixes the produced items created between Inventory 46 and Tech-spec 20, still in
"Semi-preparados". The downgrade does nothing: the data was already valid before this revision.

Revision ID: ca51f522588d
Revises: ea03d8e7e882
Create Date: 2026-12-12 21:40:12.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'ca51f522588d'
down_revision: Union[str, Sequence[str], None] = 'ea03d8e7e882'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

# Steps 4, 5, 7 and 8 of Inventory 46 §6.2.2, for the produced items. Literals, not constants.
STEPS = (
    """
    INSERT INTO inventory_categories (company_id, created_by, name, normalized_name)
    SELECT rc.company_id, rc.created_by, rc.name, rc.normalized_name
    FROM recipe_categories rc
    WHERE EXISTS (SELECT 1 FROM recipes r JOIN inventory_items i ON i.id = r.inventory_item_id
                  WHERE r.category_id = rc.id AND i.kind = 'semi_prepared')
    ORDER BY rc.company_id, rc.normalized_name, rc.id
    ON CONFLICT ON CONSTRAINT uq_inventory_categories_company_normalized_name DO NOTHING
    """,
    """
    UPDATE inventory_items i SET category_id = ic.id
    FROM recipes r, recipe_categories rc, inventory_categories ic
    WHERE i.kind = 'semi_prepared' AND r.inventory_item_id = i.id AND rc.id = r.category_id
      AND ic.company_id = i.company_id AND ic.normalized_name = rc.normalized_name
      AND i.category_id IS DISTINCT FROM ic.id
    """,
    """
    INSERT INTO inventory_group_categories (company_id, created_by, group_id, category_id)
    SELECT DISTINCT i.company_id, c.created_by, i.group_id, i.category_id
    FROM inventory_items i JOIN inventory_categories c ON c.id = i.category_id
    WHERE i.kind = 'semi_prepared'
    ON CONFLICT ON CONSTRAINT uq_inventory_group_categories_group_category DO NOTHING
    """,
    """
    DELETE FROM inventory_categories c
    WHERE c.normalized_name = 'semi-preparados'
      AND NOT EXISTS (SELECT 1 FROM inventory_items i WHERE i.category_id = c.id)
    """,
)


def upgrade() -> None:
    for step in STEPS:
        op.execute(sa.text(step))


def downgrade() -> None:
    """Nothing to undo: the items keep the categories of their sub-recipes (valid before too)."""
