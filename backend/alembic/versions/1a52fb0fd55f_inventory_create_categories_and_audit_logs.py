"""inventory: create categories and audit logs

Revision ID: 1a52fb0fd55f
Revises: e74af3e26703
Create Date: 2026-10-07 21:18:39.212759

Categories and the append-only audit log of the inventory module (Inventory 01).
Functions and triggers are written by hand: autogenerate does not see them.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = '1a52fb0fd55f'
down_revision: Union[str, Sequence[str], None] = 'e74af3e26703'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

# Generic guard, reused by the stock ledger UPDATE trigger (Inventory 02). The default
# SQLSTATE (P0001) is never an IntegrityError, so a forbidden write is a bug (500).
APPEND_ONLY_FUNCTION = """
CREATE FUNCTION inventory_block_mutation() RETURNS trigger
LANGUAGE plpgsql AS $$
BEGIN
  RAISE EXCEPTION '% on % is not allowed: append-only table', TG_OP, TG_TABLE_NAME;
END
$$;
"""


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table('inventory_audit_logs',
    sa.Column('actor_name', sa.String(length=150), nullable=False),
    sa.Column('entity_type', sa.String(length=20), nullable=False),
    sa.Column('entity_id', sa.UUID(), nullable=False),
    sa.Column('item_id', sa.UUID(), nullable=True),
    sa.Column('entity_name', sa.String(length=120), nullable=False),
    sa.Column('action', sa.String(length=20), nullable=False),
    sa.Column('changes', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
    sa.Column('device_id', sa.String(length=100), nullable=True),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('id', sa.UUID(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('company_id', sa.UUID(), nullable=False),
    sa.Column('created_by', sa.UUID(), nullable=False),
    sa.CheckConstraint("action IN ('create', 'update', 'deactivate', 'reactivate', 'delete')", name=op.f('ck_inventory_audit_logs_action_valid')),
    sa.CheckConstraint("entity_type IN ('category', 'item', 'package')", name=op.f('ck_inventory_audit_logs_entity_type_valid')),
    sa.ForeignKeyConstraint(['company_id'], ['companies.id'], name=op.f('fk_inventory_audit_logs_company_id_companies'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['created_by'], ['users.id'], name=op.f('fk_inventory_audit_logs_created_by_users'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_inventory_audit_logs'))
    )
    op.create_index(op.f('ix_inventory_audit_logs_company_id'), 'inventory_audit_logs', ['company_id'], unique=False)
    op.create_index('ix_inventory_audit_logs_item', 'inventory_audit_logs', ['company_id', 'item_id', 'created_at'], unique=False)
    op.create_table('inventory_categories',
    sa.Column('name', sa.String(length=80), nullable=False),
    sa.Column('normalized_name', sa.String(length=80), nullable=False),
    sa.Column('is_active', sa.Boolean(), server_default=sa.text('true'), nullable=False),
    sa.Column('id', sa.UUID(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('company_id', sa.UUID(), nullable=False),
    sa.Column('created_by', sa.UUID(), nullable=False),
    sa.CheckConstraint("name <> ''", name=op.f('ck_inventory_categories_name_not_blank')),
    sa.ForeignKeyConstraint(['company_id'], ['companies.id'], name=op.f('fk_inventory_categories_company_id_companies'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['created_by'], ['users.id'], name=op.f('fk_inventory_categories_created_by_users'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_inventory_categories')),
    sa.UniqueConstraint('company_id', 'normalized_name', name='uq_inventory_categories_company_normalized_name')
    )
    op.create_index(op.f('ix_inventory_categories_company_id'), 'inventory_categories', ['company_id'], unique=False)

    # Append-only audit log (decision 3)
    op.execute(APPEND_ONLY_FUNCTION)
    op.execute(
        "CREATE TRIGGER inventory_audit_logs_no_update_delete BEFORE UPDATE OR DELETE "
        "ON inventory_audit_logs FOR EACH ROW EXECUTE FUNCTION inventory_block_mutation()"
    )
    op.execute(
        "CREATE TRIGGER inventory_audit_logs_no_truncate BEFORE TRUNCATE "
        "ON inventory_audit_logs FOR EACH STATEMENT EXECUTE FUNCTION inventory_block_mutation()"
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.execute("DROP TRIGGER inventory_audit_logs_no_truncate ON inventory_audit_logs")
    op.execute("DROP TRIGGER inventory_audit_logs_no_update_delete ON inventory_audit_logs")
    op.execute("DROP FUNCTION inventory_block_mutation()")
    op.drop_index(op.f('ix_inventory_categories_company_id'), table_name='inventory_categories')
    op.drop_table('inventory_categories')
    op.drop_index('ix_inventory_audit_logs_item', table_name='inventory_audit_logs')
    op.drop_index(op.f('ix_inventory_audit_logs_company_id'), table_name='inventory_audit_logs')
    op.drop_table('inventory_audit_logs')
