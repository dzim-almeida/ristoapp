"""inventory: require item group (Inventory 47; groups decisions 5 and 7)

Every item gets a group (the ones registered between Inventory 46 and this revision get it by
the rules of Inventory 46), the group becomes required and the category optional. No audit
entry is written. The downgrade gives every item without a category the category named after
its group ("Semi-preparados" for the system group) before requiring the category again.

Revision ID: e613dfa46e9b
Revises: 097ca7dd5579
Create Date: 2026-12-12 21:05:51.219322

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'e613dfa46e9b'
down_revision: Union[str, Sequence[str], None] = '097ca7dd5579'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

# Steps 1, 2, 3, 6 and 7 of Inventory 46 §6.2.2, only for the items still without a group.
# Literals, not the module constants: a migration does not change when the code does.
FILL_STEPS = (
    # System group "Produção" (decision 10), unless the company already has one
    """
    INSERT INTO inventory_groups (company_id, created_by, name, normalized_name, is_system)
    SELECT DISTINCT ON (i.company_id) i.company_id, i.created_by, 'Produção', 'producao', true
    FROM inventory_items i
    WHERE i.kind = 'semi_prepared' AND i.group_id IS NULL
    ORDER BY i.company_id, i.created_at, i.id
    ON CONFLICT (company_id) WHERE is_system DO NOTHING
    """,
    # One group per category of raw items without a group; "producao" is reserved (Inventory 46 D2)
    """
    INSERT INTO inventory_groups (company_id, created_by, name, normalized_name, is_system)
    SELECT c.company_id, c.created_by,
           CASE WHEN c.normalized_name = 'producao' THEN c.name || ' (comprados)' ELSE c.name END,
           CASE WHEN c.normalized_name = 'producao' THEN 'producao (comprados)' ELSE c.normalized_name END,
           false
    FROM inventory_categories c
    WHERE EXISTS (SELECT 1 FROM inventory_items i
                  WHERE i.category_id = c.id AND i.kind = 'raw' AND i.group_id IS NULL)
    ORDER BY c.company_id, c.normalized_name, c.id
    ON CONFLICT ON CONSTRAINT uq_inventory_groups_company_normalized_name DO NOTHING
    """,
    """
    UPDATE inventory_items i SET group_id = g.id
    FROM inventory_categories c, inventory_groups g
    WHERE i.group_id IS NULL AND i.kind = 'raw' AND c.id = i.category_id
      AND g.company_id = i.company_id AND NOT g.is_system
      AND g.normalized_name = CASE WHEN c.normalized_name = 'producao' THEN 'producao (comprados)'
                                   ELSE c.normalized_name END
    """,
    """
    UPDATE inventory_items i SET group_id = g.id
    FROM inventory_groups g
    WHERE i.group_id IS NULL AND i.kind = 'semi_prepared' AND g.company_id = i.company_id AND g.is_system
    """,
    # Every (group, category) in use is a link: an item's category must be linked to its group
    """
    INSERT INTO inventory_group_categories (company_id, created_by, group_id, category_id)
    SELECT DISTINCT i.company_id, c.created_by, i.group_id, i.category_id
    FROM inventory_items i JOIN inventory_categories c ON c.id = i.category_id
    ON CONFLICT ON CONSTRAINT uq_inventory_group_categories_group_category DO NOTHING
    """,
    """
    DO $$ BEGIN
      IF EXISTS (SELECT 1 FROM inventory_items WHERE group_id IS NULL) THEN
        RAISE EXCEPTION 'inventory items left without a group';
      END IF;
    END $$
    """,
)

# ADR-003 §5: the category comes back from the group of the items without one
RESTORE_STEPS = (
    """
    INSERT INTO inventory_categories (company_id, created_by, name, normalized_name)
    SELECT DISTINCT ON (g.id) g.company_id, g.created_by,
           CASE WHEN g.is_system THEN 'Semi-preparados' ELSE g.name END,
           CASE WHEN g.is_system THEN 'semi-preparados' ELSE g.normalized_name END
    FROM inventory_items i JOIN inventory_groups g ON g.id = i.group_id
    WHERE i.category_id IS NULL
    ORDER BY g.id
    ON CONFLICT ON CONSTRAINT uq_inventory_categories_company_normalized_name DO NOTHING
    """,
    """
    UPDATE inventory_items i SET category_id = c.id
    FROM inventory_groups g, inventory_categories c
    WHERE i.category_id IS NULL AND g.id = i.group_id AND c.company_id = i.company_id
      AND c.normalized_name = CASE WHEN g.is_system THEN 'semi-preparados' ELSE g.normalized_name END
    """,
    """
    INSERT INTO inventory_group_categories (company_id, created_by, group_id, category_id)
    SELECT DISTINCT i.company_id, c.created_by, i.group_id, i.category_id
    FROM inventory_items i JOIN inventory_categories c ON c.id = i.category_id
    ON CONFLICT ON CONSTRAINT uq_inventory_group_categories_group_category DO NOTHING
    """,
    """
    DO $$ BEGIN
      IF EXISTS (SELECT 1 FROM inventory_items WHERE category_id IS NULL) THEN
        RAISE EXCEPTION 'inventory items left without a category';
      END IF;
    END $$
    """,
)


def upgrade() -> None:
    for step in FILL_STEPS:
        op.execute(sa.text(step))
    op.alter_column('inventory_items', 'group_id', existing_type=sa.UUID(), nullable=False)
    op.alter_column('inventory_items', 'category_id', existing_type=sa.UUID(), nullable=True)


def downgrade() -> None:
    for step in RESTORE_STEPS:
        op.execute(sa.text(step))
    op.alter_column('inventory_items', 'category_id', existing_type=sa.UUID(), nullable=False)
    op.alter_column('inventory_items', 'group_id', existing_type=sa.UUID(), nullable=True)
