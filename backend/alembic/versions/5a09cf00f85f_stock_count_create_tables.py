"""stock_count: create tables (Stock-Count 01; stock-count decisions 9, 10, 11, 18, 31, 33 and 34)

Groups, routines, executions, count items, rounds, measurements, events and the CT counter.
The module only reads the stock: nothing here touches the ledger. The downgrade refuses to
erase count history.

Revision ID: 5a09cf00f85f
Revises: 6eefddedecbd
Create Date: 2026-11-25 18:04:59.773927

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = '5a09cf00f85f'
down_revision: Union[str, Sequence[str], None] = '6eefddedecbd'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table('stock_count_counters',
    sa.Column('company_id', sa.UUID(), nullable=False),
    sa.Column('kind', sa.String(length=20), nullable=False),
    sa.Column('last_number', sa.Integer(), nullable=False),
    sa.CheckConstraint("kind IN ('execution')", name=op.f('ck_stock_count_counters_kind_valid')),
    sa.ForeignKeyConstraint(['company_id'], ['companies.id'], name=op.f('fk_stock_count_counters_company_id_companies'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('company_id', 'kind', name=op.f('pk_stock_count_counters'))
    )
    op.create_table('stock_count_groups',
    sa.Column('name', sa.String(length=120), nullable=False),
    sa.Column('normalized_name', sa.String(length=120), nullable=False),
    sa.Column('description', sa.String(length=1000), nullable=True),
    sa.Column('is_active', sa.Boolean(), server_default=sa.text('true'), nullable=False),
    sa.Column('last_changed_by_name', sa.String(length=150), nullable=False),
    sa.Column('id', sa.UUID(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('company_id', sa.UUID(), nullable=False),
    sa.Column('created_by', sa.UUID(), nullable=False),
    sa.CheckConstraint("name <> ''", name=op.f('ck_stock_count_groups_name_not_blank')),
    sa.ForeignKeyConstraint(['company_id'], ['companies.id'], name=op.f('fk_stock_count_groups_company_id_companies'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['created_by'], ['users.id'], name=op.f('fk_stock_count_groups_created_by_users'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_stock_count_groups')),
    sa.UniqueConstraint('company_id', 'normalized_name', name='uq_stock_count_groups_company_name')
    )
    op.create_index(op.f('ix_stock_count_groups_company_id'), 'stock_count_groups', ['company_id'], unique=False)
    op.create_table('stock_count_routines',
    sa.Column('name', sa.String(length=120), nullable=False),
    sa.Column('normalized_name', sa.String(length=120), nullable=False),
    sa.Column('instructions', sa.String(length=1000), nullable=True),
    sa.Column('default_responsible_id', sa.UUID(), nullable=False),
    sa.Column('default_responsible_name', sa.String(length=150), nullable=False),
    sa.Column('modality', sa.String(length=10), server_default=sa.text("'blind'"), nullable=False),
    sa.Column('frequency', sa.String(length=10), nullable=False),
    sa.Column('weekdays', postgresql.ARRAY(sa.SmallInteger()), nullable=True),
    sa.Column('month_day', sa.SmallInteger(), nullable=True),
    sa.Column('starts_on', sa.Date(), nullable=False),
    sa.Column('scheduled_time', sa.Time(), nullable=False),
    sa.Column('timezone', sa.String(length=40), server_default=sa.text("'America/Sao_Paulo'"), nullable=False),
    sa.Column('status', sa.String(length=10), server_default=sa.text("'active'"), nullable=False),
    sa.Column('last_changed_by_name', sa.String(length=150), nullable=False),
    sa.Column('id', sa.UUID(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('company_id', sa.UUID(), nullable=False),
    sa.Column('created_by', sa.UUID(), nullable=False),
    sa.CheckConstraint("(frequency = 'monthly') = (month_day IS NOT NULL) AND (month_day IS NULL OR month_day BETWEEN 1 AND 31)", name=op.f('ck_stock_count_routines_month_day_match')),
    sa.CheckConstraint("(frequency = 'weekly') = (weekdays IS NOT NULL) AND (weekdays IS NULL OR (cardinality(weekdays) BETWEEN 1 AND 7 AND weekdays <@ ARRAY[1,2,3,4,5,6,7]::smallint[]))", name=op.f('ck_stock_count_routines_weekdays_match')),
    sa.CheckConstraint("frequency IN ('daily', 'weekly', 'biweekly', 'monthly')", name=op.f('ck_stock_count_routines_frequency_valid')),
    sa.CheckConstraint("modality IN ('blind', 'open')", name=op.f('ck_stock_count_routines_modality_valid')),
    sa.CheckConstraint("name <> ''", name=op.f('ck_stock_count_routines_name_not_blank')),
    sa.CheckConstraint("status IN ('active', 'paused')", name=op.f('ck_stock_count_routines_status_valid')),
    sa.ForeignKeyConstraint(['company_id'], ['companies.id'], name=op.f('fk_stock_count_routines_company_id_companies'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['created_by'], ['users.id'], name=op.f('fk_stock_count_routines_created_by_users'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['default_responsible_id'], ['users.id'], name=op.f('fk_stock_count_routines_default_responsible_id_users'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_stock_count_routines')),
    sa.UniqueConstraint('company_id', 'normalized_name', name='uq_stock_count_routines_company_name')
    )
    op.create_index(op.f('ix_stock_count_routines_company_id'), 'stock_count_routines', ['company_id'], unique=False)
    op.create_table('stock_count_executions',
    sa.Column('code_number', sa.Integer(), nullable=False),
    sa.Column('scope', sa.String(length=12), nullable=False),
    sa.Column('routine_id', sa.UUID(), nullable=True),
    sa.Column('routine_name', sa.String(length=120), nullable=True),
    sa.Column('scheduled_for', sa.Date(), nullable=True),
    sa.Column('timezone', sa.String(length=40), server_default=sa.text("'America/Sao_Paulo'"), nullable=False),
    sa.Column('modality', sa.String(length=10), nullable=False),
    sa.Column('instructions', sa.String(length=1000), nullable=True),
    sa.Column('status', sa.String(length=20), nullable=False),
    sa.Column('default_responsible_id', sa.UUID(), nullable=True),
    sa.Column('responsible_id', sa.UUID(), nullable=False),
    sa.Column('responsible_name', sa.String(length=150), nullable=False),
    sa.Column('created_by_name', sa.String(length=150), nullable=False),
    sa.Column('corrects_execution_id', sa.UUID(), nullable=True),
    sa.Column('started_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('submitted_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('validated_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('validated_by', sa.UUID(), nullable=True),
    sa.Column('validated_by_name', sa.String(length=150), nullable=True),
    sa.Column('cancelled_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('cancelled_by', sa.UUID(), nullable=True),
    sa.Column('cancelled_by_name', sa.String(length=150), nullable=True),
    sa.Column('cancel_reason', sa.String(length=500), nullable=True),
    sa.Column('id', sa.UUID(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('company_id', sa.UUID(), nullable=False),
    sa.Column('created_by', sa.UUID(), nullable=False),
    sa.CheckConstraint("(routine_id IS NULL) = (scheduled_for IS NULL) AND (routine_id IS NULL) = (routine_name IS NULL) AND (scope = 'routine') = (routine_id IS NOT NULL)", name=op.f('ck_stock_count_executions_routine_consistent')),
    sa.CheckConstraint("(status = 'draft' AND started_at IS NULL AND submitted_at IS NULL AND validated_at IS NULL AND cancelled_at IS NULL) OR (status = 'in_progress' AND started_at IS NOT NULL AND validated_at IS NULL AND cancelled_at IS NULL) OR (status = 'awaiting_validation' AND started_at IS NOT NULL AND submitted_at IS NOT NULL AND validated_at IS NULL AND cancelled_at IS NULL) OR (status = 'completed' AND started_at IS NOT NULL AND submitted_at IS NOT NULL AND validated_at IS NOT NULL AND validated_by IS NOT NULL AND validated_by_name IS NOT NULL AND cancelled_at IS NULL) OR (status = 'cancelled' AND cancelled_at IS NOT NULL AND cancelled_by IS NOT NULL AND cancelled_by_name IS NOT NULL AND cancel_reason IS NOT NULL AND validated_at IS NULL)", name=op.f('ck_stock_count_executions_status_columns_consistent')),
    sa.CheckConstraint("modality IN ('blind', 'open')", name=op.f('ck_stock_count_executions_modality_valid')),
    sa.CheckConstraint("scope IN ('routine', 'all', 'categories', 'groups', 'items')", name=op.f('ck_stock_count_executions_scope_valid')),
    sa.CheckConstraint("status <> 'draft' OR routine_id IS NULL", name=op.f('ck_stock_count_executions_draft_is_ad_hoc')),
    sa.CheckConstraint("status IN ('draft', 'in_progress', 'awaiting_validation', 'completed', 'cancelled')", name=op.f('ck_stock_count_executions_status_valid')),
    sa.CheckConstraint('corrects_execution_id IS NULL OR corrects_execution_id <> id', name=op.f('ck_stock_count_executions_correction_not_self')),
    sa.ForeignKeyConstraint(['cancelled_by'], ['users.id'], name=op.f('fk_stock_count_executions_cancelled_by_users'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['company_id'], ['companies.id'], name=op.f('fk_stock_count_executions_company_id_companies'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['corrects_execution_id'], ['stock_count_executions.id'], name=op.f('fk_stock_count_executions_corrects_execution_id_stock_count_executions'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['created_by'], ['users.id'], name=op.f('fk_stock_count_executions_created_by_users'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['default_responsible_id'], ['users.id'], name=op.f('fk_stock_count_executions_default_responsible_id_users'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['responsible_id'], ['users.id'], name=op.f('fk_stock_count_executions_responsible_id_users'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['routine_id'], ['stock_count_routines.id'], name=op.f('fk_stock_count_executions_routine_id_stock_count_routines'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['validated_by'], ['users.id'], name=op.f('fk_stock_count_executions_validated_by_users'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_stock_count_executions')),
    sa.UniqueConstraint('company_id', 'code_number', name='uq_stock_count_executions_company_code')
    )
    op.create_index(op.f('ix_stock_count_executions_company_id'), 'stock_count_executions', ['company_id'], unique=False)
    op.create_index('ix_stock_count_executions_company_scheduled', 'stock_count_executions', ['company_id', 'scheduled_for'], unique=False)
    op.create_index('ix_stock_count_executions_company_status', 'stock_count_executions', ['company_id', 'status'], unique=False)
    op.create_index('ix_stock_count_executions_company_validated', 'stock_count_executions', ['company_id', 'validated_at'], unique=False, postgresql_where=sa.text('validated_at IS NOT NULL'))
    op.create_index('uq_stock_count_executions_correction', 'stock_count_executions', ['corrects_execution_id'], unique=True, postgresql_where=sa.text("corrects_execution_id IS NOT NULL AND status <> 'cancelled'"))
    op.create_index('uq_stock_count_executions_open_per_routine', 'stock_count_executions', ['routine_id'], unique=True, postgresql_where=sa.text("status IN ('in_progress', 'awaiting_validation')"))
    op.create_index('uq_stock_count_executions_routine_date', 'stock_count_executions', ['routine_id', 'scheduled_for'], unique=True, postgresql_where=sa.text('routine_id IS NOT NULL'))
    op.create_table('stock_count_routine_groups',
    sa.Column('routine_id', sa.UUID(), nullable=False),
    sa.Column('group_id', sa.UUID(), nullable=False),
    sa.Column('position', sa.Integer(), nullable=False),
    sa.Column('id', sa.UUID(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('company_id', sa.UUID(), nullable=False),
    sa.CheckConstraint('position >= 0', name=op.f('ck_stock_count_routine_groups_position_not_negative')),
    sa.ForeignKeyConstraint(['company_id'], ['companies.id'], name=op.f('fk_stock_count_routine_groups_company_id_companies'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['group_id'], ['stock_count_groups.id'], name=op.f('fk_stock_count_routine_groups_group_id_stock_count_groups'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['routine_id'], ['stock_count_routines.id'], name=op.f('fk_stock_count_routine_groups_routine_id_stock_count_routines'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_stock_count_routine_groups')),
    sa.UniqueConstraint('routine_id', 'group_id', name='uq_stock_count_routine_groups_routine_group')
    )
    op.create_index(op.f('ix_stock_count_routine_groups_company_id'), 'stock_count_routine_groups', ['company_id'], unique=False)
    op.create_index(op.f('ix_stock_count_routine_groups_group_id'), 'stock_count_routine_groups', ['group_id'], unique=False)
    op.create_table('stock_count_execution_groups',
    sa.Column('execution_id', sa.UUID(), nullable=False),
    sa.Column('group_id', sa.UUID(), nullable=False),
    sa.Column('group_name', sa.String(length=120), nullable=False),
    sa.Column('position', sa.Integer(), nullable=False),
    sa.Column('id', sa.UUID(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('company_id', sa.UUID(), nullable=False),
    sa.CheckConstraint('position >= 0', name=op.f('ck_stock_count_execution_groups_position_not_negative')),
    sa.ForeignKeyConstraint(['company_id'], ['companies.id'], name=op.f('fk_stock_count_execution_groups_company_id_companies'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['execution_id'], ['stock_count_executions.id'], name=op.f('fk_stock_count_execution_groups_execution_id_stock_count_executions'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['group_id'], ['stock_count_groups.id'], name=op.f('fk_stock_count_execution_groups_group_id_stock_count_groups'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_stock_count_execution_groups')),
    sa.UniqueConstraint('execution_id', 'group_id', name='uq_stock_count_execution_groups_group'),
    sa.UniqueConstraint('execution_id', 'position', name='uq_stock_count_execution_groups_position')
    )
    op.create_index(op.f('ix_stock_count_execution_groups_company_id'), 'stock_count_execution_groups', ['company_id'], unique=False)
    op.create_index(op.f('ix_stock_count_execution_groups_group_id'), 'stock_count_execution_groups', ['group_id'], unique=False)
    op.create_table('stock_count_group_items',
    sa.Column('group_id', sa.UUID(), nullable=False),
    sa.Column('item_id', sa.UUID(), nullable=False),
    sa.Column('position', sa.Integer(), nullable=False),
    sa.Column('id', sa.UUID(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('company_id', sa.UUID(), nullable=False),
    sa.CheckConstraint('position >= 0', name=op.f('ck_stock_count_group_items_position_not_negative')),
    sa.ForeignKeyConstraint(['company_id'], ['companies.id'], name=op.f('fk_stock_count_group_items_company_id_companies'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['group_id'], ['stock_count_groups.id'], name=op.f('fk_stock_count_group_items_group_id_stock_count_groups'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['item_id'], ['inventory_items.id'], name=op.f('fk_stock_count_group_items_item_id_inventory_items'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_stock_count_group_items')),
    sa.UniqueConstraint('group_id', 'item_id', name='uq_stock_count_group_items_group_item')
    )
    op.create_index(op.f('ix_stock_count_group_items_company_id'), 'stock_count_group_items', ['company_id'], unique=False)
    op.create_index('ix_stock_count_group_items_group_position', 'stock_count_group_items', ['group_id', 'position'], unique=False)
    op.create_index(op.f('ix_stock_count_group_items_item_id'), 'stock_count_group_items', ['item_id'], unique=False)
    op.create_table('stock_count_items',
    sa.Column('execution_id', sa.UUID(), nullable=False),
    sa.Column('item_id', sa.UUID(), nullable=False),
    sa.Column('position', sa.Integer(), nullable=False),
    sa.Column('item_name', sa.String(length=120), nullable=False),
    sa.Column('item_sku', sa.String(length=40), nullable=True),
    sa.Column('category_name', sa.String(length=80), nullable=False),
    sa.Column('kind', sa.String(length=20), nullable=False),
    sa.Column('unit', sa.String(length=2), nullable=False),
    sa.Column('base_unit', sa.String(length=2), nullable=False),
    sa.Column('status', sa.String(length=10), server_default=sa.text("'pending'"), nullable=False),
    sa.Column('version', sa.Integer(), server_default=sa.text('1'), nullable=False),
    sa.Column('cause', sa.String(length=30), nullable=True),
    sa.Column('excluded_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('excluded_by', sa.UUID(), nullable=True),
    sa.Column('excluded_by_name', sa.String(length=150), nullable=True),
    sa.Column('excluded_reason', sa.String(length=500), nullable=True),
    sa.Column('id', sa.UUID(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('company_id', sa.UUID(), nullable=False),
    sa.CheckConstraint("(status = 'excluded') = (excluded_at IS NOT NULL AND excluded_by IS NOT NULL AND excluded_by_name IS NOT NULL AND excluded_reason IS NOT NULL)", name=op.f('ck_stock_count_items_exclusion_consistent')),
    sa.CheckConstraint("cause IS NULL OR cause IN ('breakage', 'waste', 'unlogged_consumption', 'unlogged_entry', 'count_error', 'unidentified')", name=op.f('ck_stock_count_items_cause_valid')),
    sa.CheckConstraint("kind IN ('raw', 'semi_prepared')", name=op.f('ck_stock_count_items_kind_valid')),
    sa.CheckConstraint("status IN ('pending', 'counted', 'excluded')", name=op.f('ck_stock_count_items_status_valid')),
    sa.CheckConstraint('position >= 0', name=op.f('ck_stock_count_items_position_not_negative')),
    sa.CheckConstraint('version >= 1', name=op.f('ck_stock_count_items_version_positive')),
    sa.ForeignKeyConstraint(['company_id'], ['companies.id'], name=op.f('fk_stock_count_items_company_id_companies'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['excluded_by'], ['users.id'], name=op.f('fk_stock_count_items_excluded_by_users'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['execution_id'], ['stock_count_executions.id'], name=op.f('fk_stock_count_items_execution_id_stock_count_executions'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['item_id'], ['inventory_items.id'], name=op.f('fk_stock_count_items_item_id_inventory_items'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_stock_count_items')),
    sa.UniqueConstraint('execution_id', 'item_id', name='uq_stock_count_items_execution_item'),
    sa.UniqueConstraint('execution_id', 'position', name='uq_stock_count_items_execution_position')
    )
    op.create_index(op.f('ix_stock_count_items_company_id'), 'stock_count_items', ['company_id'], unique=False)
    op.create_index(op.f('ix_stock_count_items_execution_id'), 'stock_count_items', ['execution_id'], unique=False)
    op.create_index(op.f('ix_stock_count_items_item_id'), 'stock_count_items', ['item_id'], unique=False)
    op.create_table('stock_count_events',
    sa.Column('execution_id', sa.UUID(), nullable=False),
    sa.Column('count_item_id', sa.UUID(), nullable=True),
    sa.Column('event_type', sa.String(length=20), nullable=False),
    sa.Column('actor_name', sa.String(length=150), nullable=False),
    sa.Column('reason', sa.String(length=500), nullable=True),
    sa.Column('details', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('id', sa.UUID(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('company_id', sa.UUID(), nullable=False),
    sa.Column('created_by', sa.UUID(), nullable=False),
    sa.CheckConstraint("event_type IN ('started', 'submitted', 'assigned', 'item_excluded', 'cancelled', 'recount_requested', 'validated', 'day_cancelled')", name=op.f('ck_stock_count_events_event_type_valid')),
    sa.ForeignKeyConstraint(['company_id'], ['companies.id'], name=op.f('fk_stock_count_events_company_id_companies'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['count_item_id'], ['stock_count_items.id'], name=op.f('fk_stock_count_events_count_item_id_stock_count_items'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['created_by'], ['users.id'], name=op.f('fk_stock_count_events_created_by_users'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['execution_id'], ['stock_count_executions.id'], name=op.f('fk_stock_count_events_execution_id_stock_count_executions'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_stock_count_events'))
    )
    op.create_index(op.f('ix_stock_count_events_company_id'), 'stock_count_events', ['company_id'], unique=False)
    op.create_index(op.f('ix_stock_count_events_count_item_id'), 'stock_count_events', ['count_item_id'], unique=False)
    op.create_index('ix_stock_count_events_execution_created', 'stock_count_events', ['execution_id', 'created_at'], unique=False)
    op.create_table('stock_count_execution_group_items',
    sa.Column('execution_group_id', sa.UUID(), nullable=False),
    sa.Column('count_item_id', sa.UUID(), nullable=False),
    sa.Column('position', sa.Integer(), nullable=False),
    sa.Column('id', sa.UUID(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('company_id', sa.UUID(), nullable=False),
    sa.CheckConstraint('position >= 0', name=op.f('ck_stock_count_execution_group_items_position_not_negative')),
    sa.ForeignKeyConstraint(['company_id'], ['companies.id'], name=op.f('fk_stock_count_execution_group_items_company_id_companies'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['count_item_id'], ['stock_count_items.id'], name=op.f('fk_stock_count_execution_group_items_count_item_id_stock_count_items'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['execution_group_id'], ['stock_count_execution_groups.id'], name=op.f('fk_stock_count_execution_group_items_execution_group_id_stock_count_execution_groups'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_stock_count_execution_group_items')),
    sa.UniqueConstraint('execution_group_id', 'count_item_id', name='uq_stock_count_execution_group_items_group_item'),
    sa.UniqueConstraint('execution_group_id', 'position', name='uq_stock_count_execution_group_items_position')
    )
    op.create_index(op.f('ix_stock_count_execution_group_items_company_id'), 'stock_count_execution_group_items', ['company_id'], unique=False)
    op.create_index(op.f('ix_stock_count_execution_group_items_count_item_id'), 'stock_count_execution_group_items', ['count_item_id'], unique=False)
    op.create_table('stock_count_rounds',
    sa.Column('count_item_id', sa.UUID(), nullable=False),
    sa.Column('number', sa.Integer(), nullable=False),
    sa.Column('kind', sa.String(length=10), nullable=False),
    sa.Column('status', sa.String(length=12), server_default=sa.text("'open'"), nullable=False),
    sa.Column('reference_balance', sa.Numeric(precision=20, scale=4), nullable=False),
    sa.Column('reference_average_cost', sa.Numeric(precision=20, scale=8), nullable=True),
    sa.Column('ledger_marker_start', sa.BigInteger(), nullable=False),
    sa.Column('ledger_marker_end', sa.BigInteger(), nullable=True),
    sa.Column('moved_during_count', sa.Boolean(), server_default=sa.text('false'), nullable=False),
    sa.Column('reference_taken_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('requested_by', sa.UUID(), nullable=True),
    sa.Column('requested_by_name', sa.String(length=150), nullable=True),
    sa.Column('request_reason', sa.String(length=500), nullable=True),
    sa.Column('started_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('submitted_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('id', sa.UUID(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('company_id', sa.UUID(), nullable=False),
    sa.CheckConstraint("(kind = 'recount') = (request_reason IS NOT NULL AND requested_by IS NOT NULL AND requested_by_name IS NOT NULL)", name=op.f('ck_stock_count_rounds_recount_has_request')),
    sa.CheckConstraint("(status = 'open') = (submitted_at IS NULL)", name=op.f('ck_stock_count_rounds_submitted_consistent')),
    sa.CheckConstraint("kind IN ('initial', 'recount')", name=op.f('ck_stock_count_rounds_kind_valid')),
    sa.CheckConstraint("status IN ('open', 'submitted', 'superseded')", name=op.f('ck_stock_count_rounds_status_valid')),
    sa.CheckConstraint('number >= 1', name=op.f('ck_stock_count_rounds_number_positive')),
    sa.CheckConstraint('reference_balance >= 0 AND ledger_marker_start >= 0', name=op.f('ck_stock_count_rounds_reference_not_negative')),
    sa.ForeignKeyConstraint(['company_id'], ['companies.id'], name=op.f('fk_stock_count_rounds_company_id_companies'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['count_item_id'], ['stock_count_items.id'], name=op.f('fk_stock_count_rounds_count_item_id_stock_count_items'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['requested_by'], ['users.id'], name=op.f('fk_stock_count_rounds_requested_by_users'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_stock_count_rounds')),
    sa.UniqueConstraint('count_item_id', 'number', name='uq_stock_count_rounds_item_number')
    )
    op.create_index(op.f('ix_stock_count_rounds_company_id'), 'stock_count_rounds', ['company_id'], unique=False)
    op.create_index('uq_stock_count_rounds_live_per_item', 'stock_count_rounds', ['count_item_id'], unique=True, postgresql_where=sa.text("status IN ('open', 'submitted')"))
    op.create_table('stock_count_measurements',
    sa.Column('round_id', sa.UUID(), nullable=False),
    sa.Column('position', sa.Integer(), nullable=False),
    sa.Column('input_quantity', sa.Numeric(precision=14, scale=3), nullable=False),
    sa.Column('input_unit', sa.String(length=2), nullable=True),
    sa.Column('package_id', sa.UUID(), nullable=True),
    sa.Column('package_name', sa.String(length=60), nullable=True),
    sa.Column('applied_factor', sa.Numeric(precision=14, scale=4), nullable=False),
    sa.Column('base_quantity', sa.Numeric(precision=20, scale=4), nullable=False),
    sa.Column('created_by_name', sa.String(length=150), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('id', sa.UUID(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('company_id', sa.UUID(), nullable=False),
    sa.Column('created_by', sa.UUID(), nullable=False),
    sa.CheckConstraint("input_unit IS NULL OR input_unit IN ('kg', 'g', 'l', 'ml', 'un')", name=op.f('ck_stock_count_measurements_input_unit_valid')),
    sa.CheckConstraint('(input_unit IS NULL) <> (package_id IS NULL)', name=op.f('ck_stock_count_measurements_unit_or_package')),
    sa.CheckConstraint('(package_id IS NULL) = (package_name IS NULL)', name=op.f('ck_stock_count_measurements_package_name_match')),
    sa.CheckConstraint('applied_factor > 0', name=op.f('ck_stock_count_measurements_factor_positive')),
    sa.CheckConstraint('input_quantity >= 0 AND base_quantity >= 0', name=op.f('ck_stock_count_measurements_quantity_not_negative')),
    sa.CheckConstraint('position >= 0', name=op.f('ck_stock_count_measurements_position_not_negative')),
    sa.ForeignKeyConstraint(['company_id'], ['companies.id'], name=op.f('fk_stock_count_measurements_company_id_companies'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['created_by'], ['users.id'], name=op.f('fk_stock_count_measurements_created_by_users'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['package_id'], ['inventory_item_packages.id'], name=op.f('fk_stock_count_measurements_package_id_inventory_item_packages')),
    sa.ForeignKeyConstraint(['round_id'], ['stock_count_rounds.id'], name=op.f('fk_stock_count_measurements_round_id_stock_count_rounds'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_stock_count_measurements')),
    sa.UniqueConstraint('round_id', 'position', name='uq_stock_count_measurements_round_position')
    )
    op.create_index(op.f('ix_stock_count_measurements_company_id'), 'stock_count_measurements', ['company_id'], unique=False)
    op.create_index(op.f('ix_stock_count_measurements_package_id'), 'stock_count_measurements', ['package_id'], unique=False)
    op.create_index(op.f('ix_stock_count_measurements_round_id'), 'stock_count_measurements', ['round_id'], unique=False)


def downgrade() -> None:
    """Downgrade schema."""
    op.execute(
        """
        DO $$
        BEGIN
            IF EXISTS (SELECT 1 FROM stock_count_executions) THEN
                RAISE EXCEPTION 'stock_count_executions has rows: the downgrade would erase count history';
            END IF;
        END
        $$;
        """
    )
    op.drop_index(op.f('ix_stock_count_measurements_round_id'), table_name='stock_count_measurements')
    op.drop_index(op.f('ix_stock_count_measurements_package_id'), table_name='stock_count_measurements')
    op.drop_index(op.f('ix_stock_count_measurements_company_id'), table_name='stock_count_measurements')
    op.drop_table('stock_count_measurements')
    op.drop_index('uq_stock_count_rounds_live_per_item', table_name='stock_count_rounds', postgresql_where=sa.text("status IN ('open', 'submitted')"))
    op.drop_index(op.f('ix_stock_count_rounds_company_id'), table_name='stock_count_rounds')
    op.drop_table('stock_count_rounds')
    op.drop_index(op.f('ix_stock_count_execution_group_items_count_item_id'), table_name='stock_count_execution_group_items')
    op.drop_index(op.f('ix_stock_count_execution_group_items_company_id'), table_name='stock_count_execution_group_items')
    op.drop_table('stock_count_execution_group_items')
    op.drop_index('ix_stock_count_events_execution_created', table_name='stock_count_events')
    op.drop_index(op.f('ix_stock_count_events_count_item_id'), table_name='stock_count_events')
    op.drop_index(op.f('ix_stock_count_events_company_id'), table_name='stock_count_events')
    op.drop_table('stock_count_events')
    op.drop_index(op.f('ix_stock_count_items_item_id'), table_name='stock_count_items')
    op.drop_index(op.f('ix_stock_count_items_execution_id'), table_name='stock_count_items')
    op.drop_index(op.f('ix_stock_count_items_company_id'), table_name='stock_count_items')
    op.drop_table('stock_count_items')
    op.drop_index(op.f('ix_stock_count_group_items_item_id'), table_name='stock_count_group_items')
    op.drop_index('ix_stock_count_group_items_group_position', table_name='stock_count_group_items')
    op.drop_index(op.f('ix_stock_count_group_items_company_id'), table_name='stock_count_group_items')
    op.drop_table('stock_count_group_items')
    op.drop_index(op.f('ix_stock_count_execution_groups_group_id'), table_name='stock_count_execution_groups')
    op.drop_index(op.f('ix_stock_count_execution_groups_company_id'), table_name='stock_count_execution_groups')
    op.drop_table('stock_count_execution_groups')
    op.drop_index(op.f('ix_stock_count_routine_groups_group_id'), table_name='stock_count_routine_groups')
    op.drop_index(op.f('ix_stock_count_routine_groups_company_id'), table_name='stock_count_routine_groups')
    op.drop_table('stock_count_routine_groups')
    op.drop_index('uq_stock_count_executions_routine_date', table_name='stock_count_executions', postgresql_where=sa.text('routine_id IS NOT NULL'))
    op.drop_index('uq_stock_count_executions_open_per_routine', table_name='stock_count_executions', postgresql_where=sa.text("status IN ('in_progress', 'awaiting_validation')"))
    op.drop_index('uq_stock_count_executions_correction', table_name='stock_count_executions', postgresql_where=sa.text("corrects_execution_id IS NOT NULL AND status <> 'cancelled'"))
    op.drop_index('ix_stock_count_executions_company_validated', table_name='stock_count_executions', postgresql_where=sa.text('validated_at IS NOT NULL'))
    op.drop_index('ix_stock_count_executions_company_status', table_name='stock_count_executions')
    op.drop_index('ix_stock_count_executions_company_scheduled', table_name='stock_count_executions')
    op.drop_index(op.f('ix_stock_count_executions_company_id'), table_name='stock_count_executions')
    op.drop_table('stock_count_executions')
    op.drop_index(op.f('ix_stock_count_routines_company_id'), table_name='stock_count_routines')
    op.drop_table('stock_count_routines')
    op.drop_index(op.f('ix_stock_count_groups_company_id'), table_name='stock_count_groups')
    op.drop_table('stock_count_groups')
    op.drop_table('stock_count_counters')
