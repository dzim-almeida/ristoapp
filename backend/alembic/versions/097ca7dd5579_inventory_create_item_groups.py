"""inventory: create item groups (Inventory 46; groups ADR-003)

Groups above the categories, the N:N link between them and a nullable group on the item,
filled by the data migration: one group per category of purchased items, the system group
"Produção" for the produced items (with the category of their sub-recipe) and one link per
(group, category) in use. No limit is applied and no audit entry is written (D4).

Revision ID: 097ca7dd5579
Revises: a5ec30c7b330
Create Date: 2026-12-12 20:03:16.670692

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '097ca7dd5579'
down_revision: Union[str, Sequence[str], None] = 'a5ec30c7b330'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

ENTITY_TYPES_BEFORE = "entity_type IN ('category', 'item', 'package', 'conservation_mode')"
ENTITY_TYPES_AFTER = "entity_type IN ('category', 'item', 'package', 'conservation_mode', 'group')"

# Literals, not the module constants: a migration does not change when the code does
DATA_STEPS = (
    # 1. System group "Produção" (decision 10)
    """
    INSERT INTO inventory_groups (company_id, created_by, name, normalized_name, is_system)
    SELECT DISTINCT ON (i.company_id) i.company_id, i.created_by, 'Produção', 'producao', true
    FROM inventory_items i
    WHERE i.kind = 'semi_prepared'
    ORDER BY i.company_id, i.created_at, i.id
    """,
    # 2. One group per category of raw items; "producao" is reserved (D2); same name reuses (decision 6)
    """
    INSERT INTO inventory_groups (company_id, created_by, name, normalized_name, is_system)
    SELECT c.company_id, c.created_by,
           CASE WHEN c.normalized_name = 'producao' THEN c.name || ' (comprados)' ELSE c.name END,
           CASE WHEN c.normalized_name = 'producao' THEN 'producao (comprados)' ELSE c.normalized_name END,
           false
    FROM inventory_categories c
    WHERE EXISTS (SELECT 1 FROM inventory_items i WHERE i.category_id = c.id AND i.kind = 'raw')
    ORDER BY c.company_id, c.normalized_name, c.id
    ON CONFLICT ON CONSTRAINT uq_inventory_groups_company_normalized_name DO NOTHING
    """,
    # 3. Raw items join the group of their category and keep it (decision 6)
    """
    UPDATE inventory_items i SET group_id = g.id
    FROM inventory_categories c, inventory_groups g
    WHERE i.kind = 'raw' AND c.id = i.category_id AND g.company_id = i.company_id AND NOT g.is_system
      AND g.normalized_name = CASE WHEN c.normalized_name = 'producao' THEN 'producao (comprados)'
                                   ELSE c.normalized_name END
    """,
    # 4. Stock categories named after the sub-recipe categories, when missing (decision 10)
    """
    INSERT INTO inventory_categories (company_id, created_by, name, normalized_name)
    SELECT rc.company_id, rc.created_by, rc.name, rc.normalized_name
    FROM recipe_categories rc
    WHERE EXISTS (SELECT 1 FROM recipes r JOIN inventory_items i ON i.id = r.inventory_item_id
                  WHERE r.category_id = rc.id AND i.kind = 'semi_prepared')
    ORDER BY rc.company_id, rc.normalized_name, rc.id
    ON CONFLICT ON CONSTRAINT uq_inventory_categories_company_normalized_name DO NOTHING
    """,
    # 5. Produced items take the category of their sub-recipe; an orphan keeps its own
    """
    UPDATE inventory_items i SET category_id = ic.id
    FROM recipes r, recipe_categories rc, inventory_categories ic
    WHERE i.kind = 'semi_prepared' AND r.inventory_item_id = i.id AND rc.id = r.category_id
      AND ic.company_id = i.company_id AND ic.normalized_name = rc.normalized_name
    """,
    # 6. Produced items join the system group
    """
    UPDATE inventory_items i SET group_id = g.id
    FROM inventory_groups g
    WHERE i.kind = 'semi_prepared' AND g.company_id = i.company_id AND g.is_system
    """,
    # 7. One link per (group, category) in use (decisions 6 and 7)
    """
    INSERT INTO inventory_group_categories (company_id, created_by, group_id, category_id)
    SELECT DISTINCT i.company_id, c.created_by, i.group_id, i.category_id
    FROM inventory_items i JOIN inventory_categories c ON c.id = i.category_id
    """,
    # 8. The old system category goes when left without items (decision 22)
    """
    DELETE FROM inventory_categories c
    WHERE c.normalized_name = 'semi-preparados'
      AND NOT EXISTS (SELECT 1 FROM inventory_items i WHERE i.category_id = c.id)
    """,
    # 9. Guard: every item has a group
    """
    DO $$ BEGIN
      IF EXISTS (SELECT 1 FROM inventory_items WHERE group_id IS NULL) THEN
        RAISE EXCEPTION 'inventory items left without a group';
      END IF;
    END $$
    """,
)


def upgrade() -> None:
    op.create_table('inventory_groups',
    sa.Column('name', sa.String(length=80), nullable=False),
    sa.Column('normalized_name', sa.String(length=80), nullable=False),
    sa.Column('is_system', sa.Boolean(), server_default=sa.text('false'), nullable=False),
    sa.Column('id', sa.UUID(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('company_id', sa.UUID(), nullable=False),
    sa.Column('created_by', sa.UUID(), nullable=False),
    sa.CheckConstraint("name <> ''", name=op.f('ck_inventory_groups_name_not_blank')),
    sa.ForeignKeyConstraint(['company_id'], ['companies.id'], name=op.f('fk_inventory_groups_company_id_companies'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['created_by'], ['users.id'], name=op.f('fk_inventory_groups_created_by_users'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_inventory_groups')),
    sa.UniqueConstraint('company_id', 'normalized_name', name='uq_inventory_groups_company_normalized_name')
    )
    op.create_index(op.f('ix_inventory_groups_company_id'), 'inventory_groups', ['company_id'], unique=False)
    op.create_index('uq_inventory_groups_company_system', 'inventory_groups', ['company_id'], unique=True, postgresql_where=sa.text('is_system'))
    op.create_table('inventory_group_categories',
    sa.Column('group_id', sa.UUID(), nullable=False),
    sa.Column('category_id', sa.UUID(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('id', sa.UUID(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('company_id', sa.UUID(), nullable=False),
    sa.Column('created_by', sa.UUID(), nullable=False),
    sa.ForeignKeyConstraint(['category_id'], ['inventory_categories.id'], name=op.f('fk_inventory_group_categories_category_id_inventory_categories'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['company_id'], ['companies.id'], name=op.f('fk_inventory_group_categories_company_id_companies'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['created_by'], ['users.id'], name=op.f('fk_inventory_group_categories_created_by_users'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['group_id'], ['inventory_groups.id'], name=op.f('fk_inventory_group_categories_group_id_inventory_groups'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_inventory_group_categories')),
    sa.UniqueConstraint('group_id', 'category_id', name='uq_inventory_group_categories_group_category')
    )
    op.create_index(op.f('ix_inventory_group_categories_category_id'), 'inventory_group_categories', ['category_id'], unique=False)
    op.create_index(op.f('ix_inventory_group_categories_company_id'), 'inventory_group_categories', ['company_id'], unique=False)
    op.add_column('inventory_items', sa.Column('group_id', sa.UUID(), nullable=True))
    op.create_index(op.f('ix_inventory_items_group_id'), 'inventory_items', ['group_id'], unique=False)
    op.create_foreign_key(op.f('fk_inventory_items_group_id_inventory_groups'), 'inventory_items', 'inventory_groups', ['group_id'], ['id'], ondelete='RESTRICT')
    op.drop_constraint(op.f('ck_inventory_audit_logs_entity_type_valid'), 'inventory_audit_logs', type_='check')
    op.create_check_constraint('entity_type_valid', 'inventory_audit_logs', ENTITY_TYPES_AFTER)

    for step in DATA_STEPS:
        op.execute(sa.text(step))


def downgrade() -> None:
    # The audit log is append-only: its history of groups cannot go away (as Inventory 16 and Transactions 11 D7)
    op.execute(
        "DO $$ BEGIN IF EXISTS (SELECT 1 FROM inventory_audit_logs WHERE entity_type = 'group') "
        "THEN RAISE EXCEPTION 'inventory groups have audit history; refusing to downgrade'; END IF; END $$"
    )
    # Produced items back to the system category of Inventory 12, recreated when it was deleted
    op.execute(sa.text("""
        INSERT INTO inventory_categories (company_id, created_by, name, normalized_name)
        SELECT DISTINCT ON (i.company_id) i.company_id, i.created_by, 'Semi-preparados', 'semi-preparados'
        FROM inventory_items i WHERE i.kind = 'semi_prepared'
        ORDER BY i.company_id, i.created_at, i.id
        ON CONFLICT ON CONSTRAINT uq_inventory_categories_company_normalized_name DO NOTHING
    """))
    op.execute(sa.text("""
        UPDATE inventory_items i SET category_id = c.id FROM inventory_categories c
        WHERE i.kind = 'semi_prepared' AND c.company_id = i.company_id AND c.normalized_name = 'semi-preparados'
    """))
    op.drop_constraint(op.f('ck_inventory_audit_logs_entity_type_valid'), 'inventory_audit_logs', type_='check')
    op.create_check_constraint('entity_type_valid', 'inventory_audit_logs', ENTITY_TYPES_BEFORE)
    op.drop_constraint(op.f('fk_inventory_items_group_id_inventory_groups'), 'inventory_items', type_='foreignkey')
    op.drop_index(op.f('ix_inventory_items_group_id'), table_name='inventory_items')
    op.drop_column('inventory_items', 'group_id')
    op.drop_index(op.f('ix_inventory_group_categories_company_id'), table_name='inventory_group_categories')
    op.drop_index(op.f('ix_inventory_group_categories_category_id'), table_name='inventory_group_categories')
    op.drop_table('inventory_group_categories')
    op.drop_index('uq_inventory_groups_company_system', table_name='inventory_groups', postgresql_where=sa.text('is_system'))
    op.drop_index(op.f('ix_inventory_groups_company_id'), table_name='inventory_groups')
    op.drop_table('inventory_groups')
