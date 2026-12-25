"""stock_count add name card responsible archive

Stock-Count 49 (remodeling decisions 184, 188 and 189): the name of a count, the responsible and the
submission of a card (the frozen group), and the archive mark of a routine. Additive only: no column is
dropped or rewritten. The cards of the open counts get the responsible of their execution.

Revision ID: 7b8f707fa0d9
Revises: 7d6ec646cf40
Create Date: 2026-12-21 13:17:58.326889

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '7b8f707fa0d9'
down_revision: Union[str, Sequence[str], None] = '7d6ec646cf40'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

_CARDS = 'stock_count_execution_groups'


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column('stock_count_executions', sa.Column('name', sa.String(length=80), nullable=True))
    op.create_check_constraint(
        op.f('ck_stock_count_executions_name_not_blank'), 'stock_count_executions', "name IS NULL OR btrim(name) <> ''"
    )

    op.add_column(_CARDS, sa.Column('responsible_id', sa.UUID(), nullable=True))
    op.add_column(_CARDS, sa.Column('responsible_name', sa.String(length=150), nullable=True))
    op.add_column(_CARDS, sa.Column('submitted_at', sa.DateTime(timezone=True), nullable=True))
    op.add_column(_CARDS, sa.Column('submitted_by', sa.UUID(), nullable=True))
    op.add_column(_CARDS, sa.Column('submitted_by_name', sa.String(length=150), nullable=True))
    op.create_foreign_key(
        op.f('fk_stock_count_execution_groups_responsible_id_users'), _CARDS, 'users', ['responsible_id'], ['id'], ondelete='RESTRICT'
    )
    op.create_foreign_key(
        op.f('fk_stock_count_execution_groups_submitted_by_users'), _CARDS, 'users', ['submitted_by'], ['id'], ondelete='RESTRICT'
    )
    op.create_check_constraint(
        op.f('ck_stock_count_execution_groups_responsible_pair'), _CARDS, '(responsible_id IS NULL) = (responsible_name IS NULL)'
    )
    op.create_check_constraint(
        op.f('ck_stock_count_execution_groups_submitted_triple'),
        _CARDS,
        '(submitted_at IS NULL) = (submitted_by IS NULL) AND (submitted_at IS NULL) = (submitted_by_name IS NULL)',
    )
    op.create_check_constraint(
        op.f('ck_stock_count_execution_groups_submitted_has_responsible'),
        _CARDS,
        'submitted_at IS NULL OR responsible_id IS NOT NULL',
    )

    op.add_column('stock_count_routines', sa.Column('archived_at', sa.DateTime(timezone=True), nullable=True))

    # The cards of the open counts get the responsible of the execution; the closed ones stay without (decision 201)
    op.execute(
        """
        UPDATE stock_count_execution_groups AS card
        SET responsible_id = execution.responsible_id, responsible_name = execution.responsible_name
        FROM stock_count_executions AS execution
        WHERE card.execution_id = execution.id
          AND execution.status IN ('draft', 'in_progress', 'awaiting_validation')
        """
    )


def downgrade() -> None:
    """Downgrade schema. Drops the names and the responsibles of the cards."""
    op.drop_column('stock_count_routines', 'archived_at')
    op.drop_constraint(op.f('ck_stock_count_execution_groups_submitted_has_responsible'), _CARDS, type_='check')
    op.drop_constraint(op.f('ck_stock_count_execution_groups_submitted_triple'), _CARDS, type_='check')
    op.drop_constraint(op.f('ck_stock_count_execution_groups_responsible_pair'), _CARDS, type_='check')
    op.drop_constraint(op.f('fk_stock_count_execution_groups_submitted_by_users'), _CARDS, type_='foreignkey')
    op.drop_constraint(op.f('fk_stock_count_execution_groups_responsible_id_users'), _CARDS, type_='foreignkey')
    op.drop_column(_CARDS, 'submitted_by_name')
    op.drop_column(_CARDS, 'submitted_by')
    op.drop_column(_CARDS, 'submitted_at')
    op.drop_column(_CARDS, 'responsible_name')
    op.drop_column(_CARDS, 'responsible_id')
    op.drop_constraint(op.f('ck_stock_count_executions_name_not_blank'), 'stock_count_executions', type_='check')
    op.drop_column('stock_count_executions', 'name')
