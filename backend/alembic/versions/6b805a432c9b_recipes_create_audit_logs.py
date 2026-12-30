"""recipes: create audit logs (Tech-spec 32 §6.4)

The history of the changes of a recipe card. Append-only: its own guard function, so the module
does not depend on the one of the inventory. No data is copied: the first entry of a recipe that
already exists is its next change (D3). The downgrade refuses while there are records.

Revision ID: 6b805a432c9b
Revises: f119b0841ec0
Create Date: 2026-12-30 19:38:59.899574

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = '6b805a432c9b'
down_revision: Union[str, Sequence[str], None] = 'f119b0841ec0'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

_BLOCK_FUNCTION = """
CREATE FUNCTION recipes_block_mutation() RETURNS trigger
LANGUAGE plpgsql AS $$
BEGIN
  RAISE EXCEPTION '% on % is not allowed: append-only table', TG_OP, TG_TABLE_NAME;
END
$$;
"""


def upgrade() -> None:
    op.create_table('recipe_audit_logs',
    sa.Column('actor_name', sa.String(length=150), nullable=False),
    sa.Column('recipe_id', sa.Uuid(), nullable=False),
    sa.Column('recipe_name', sa.String(length=120), nullable=False),
    sa.Column('action', sa.String(length=20), nullable=False),
    sa.Column('changes', postgresql.JSONB(none_as_null=True, astext_type=sa.Text()), nullable=True),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('clock_timestamp()'), nullable=False),
    sa.Column('id', sa.UUID(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('company_id', sa.UUID(), nullable=False),
    sa.Column('created_by', sa.UUID(), nullable=False),
    sa.CheckConstraint("action IN ('create', 'update', 'deactivate', 'reactivate', 'single_dish', 'unit_change', 'delete')", name=op.f('ck_recipe_audit_logs_action_valid')),
    sa.ForeignKeyConstraint(['company_id'], ['companies.id'], name=op.f('fk_recipe_audit_logs_company_id_companies'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['created_by'], ['users.id'], name=op.f('fk_recipe_audit_logs_created_by_users'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_recipe_audit_logs'))
    )
    op.create_index(op.f('ix_recipe_audit_logs_company_id'), 'recipe_audit_logs', ['company_id'], unique=False)
    op.create_index('ix_recipe_audit_logs_recipe', 'recipe_audit_logs', ['company_id', 'recipe_id', 'created_at'], unique=False)

    # Autogenerate sees no trigger: written by hand, as in 1a52fb0fd55f
    op.execute(_BLOCK_FUNCTION)
    op.execute(
        "CREATE TRIGGER recipe_audit_logs_no_update_delete BEFORE UPDATE OR DELETE "
        "ON recipe_audit_logs FOR EACH ROW EXECUTE FUNCTION recipes_block_mutation()"
    )
    op.execute(
        "CREATE TRIGGER recipe_audit_logs_no_truncate BEFORE TRUNCATE "
        "ON recipe_audit_logs FOR EACH STATEMENT EXECUTE FUNCTION recipes_block_mutation()"
    )


def downgrade() -> None:
    # The history cannot go away with the table (as Inventory 46 D6)
    op.execute(
        "DO $$ BEGIN IF EXISTS (SELECT 1 FROM recipe_audit_logs) "
        "THEN RAISE EXCEPTION 'recipes have history; refusing to downgrade'; END IF; END $$"
    )
    op.execute("DROP TRIGGER recipe_audit_logs_no_truncate ON recipe_audit_logs")
    op.execute("DROP TRIGGER recipe_audit_logs_no_update_delete ON recipe_audit_logs")
    op.execute("DROP FUNCTION recipes_block_mutation()")
    op.drop_index('ix_recipe_audit_logs_recipe', table_name='recipe_audit_logs')
    op.drop_index(op.f('ix_recipe_audit_logs_company_id'), table_name='recipe_audit_logs')
    op.drop_table('recipe_audit_logs')
