"""inventory: create conservation modes (Inventory 16; production decision 52)

Where a preparation is kept, with the shelf life suggested to the recipes and an optional
ceiling. Periods in hours. The audit log learns the entity type `conservation_mode`.

Revision ID: f8883c6f2e2f
Revises: 219e3dc25ff4
Create Date: 2026-11-05 17:54:17.392546

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'f8883c6f2e2f'
down_revision: Union[str, Sequence[str], None] = '219e3dc25ff4'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

ENTITY_TYPES_BEFORE = "entity_type IN ('category', 'item', 'package')"
ENTITY_TYPES_AFTER = "entity_type IN ('category', 'item', 'package', 'conservation_mode')"


def upgrade() -> None:
    op.create_table('conservation_modes',
    sa.Column('name', sa.String(length=40), nullable=False),
    sa.Column('normalized_name', sa.String(length=40), nullable=False),
    sa.Column('temperature_range', sa.String(length=40), nullable=False),
    sa.Column('default_shelf_life_hours', sa.Integer(), nullable=False),
    sa.Column('max_shelf_life_hours', sa.Integer(), nullable=True),
    sa.Column('is_active', sa.Boolean(), server_default=sa.text('true'), nullable=False),
    sa.Column('id', sa.UUID(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('company_id', sa.UUID(), nullable=False),
    sa.Column('created_by', sa.UUID(), nullable=False),
    sa.CheckConstraint("name <> '' AND temperature_range <> ''", name=op.f('ck_conservation_modes_texts_not_blank')),
    sa.CheckConstraint('default_shelf_life_hours BETWEEN 1 AND 8760', name=op.f('ck_conservation_modes_default_valid')),
    sa.CheckConstraint('max_shelf_life_hours IS NULL OR max_shelf_life_hours BETWEEN default_shelf_life_hours AND 8760', name=op.f('ck_conservation_modes_max_valid')),
    sa.ForeignKeyConstraint(['company_id'], ['companies.id'], name=op.f('fk_conservation_modes_company_id_companies'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['created_by'], ['users.id'], name=op.f('fk_conservation_modes_created_by_users'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_conservation_modes')),
    sa.UniqueConstraint('company_id', 'normalized_name', name='uq_conservation_modes_company_name')
    )
    op.create_index('ix_conservation_modes_company_active', 'conservation_modes', ['company_id', 'is_active'], unique=False)
    op.create_index(op.f('ix_conservation_modes_company_id'), 'conservation_modes', ['company_id'], unique=False)

    op.drop_constraint(op.f('ck_inventory_audit_logs_entity_type_valid'), 'inventory_audit_logs', type_='check')
    op.create_check_constraint('entity_type_valid', 'inventory_audit_logs', ENTITY_TYPES_AFTER)


def downgrade() -> None:
    # The audit log is append-only: its history of modes cannot go away (as Transactions 11 D7)
    op.execute(
        "DO $$ BEGIN IF EXISTS (SELECT 1 FROM inventory_audit_logs WHERE entity_type = 'conservation_mode') "
        "THEN RAISE EXCEPTION 'conservation modes have audit history; refusing to downgrade'; END IF; END $$"
    )
    op.drop_constraint(op.f('ck_inventory_audit_logs_entity_type_valid'), 'inventory_audit_logs', type_='check')
    op.create_check_constraint('entity_type_valid', 'inventory_audit_logs', ENTITY_TYPES_BEFORE)

    op.drop_index(op.f('ix_conservation_modes_company_id'), table_name='conservation_modes')
    op.drop_index('ix_conservation_modes_company_active', table_name='conservation_modes')
    op.drop_table('conservation_modes')
