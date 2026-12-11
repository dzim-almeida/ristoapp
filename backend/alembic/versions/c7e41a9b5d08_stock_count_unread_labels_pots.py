"""stock_count: pots accepted above their balance (Stock-Count 31; count decision 153)

A pot weighed more than 5% above its balance is accepted by the admin, who may ask for a new label.
The label row records it in `label_reissued`; the reason of the acceptance goes in `outcome_reason`
(now also valid for the "pot" outcome); the trail gets the "pot_accepted" event.

Revision ID: c7e41a9b5d08
Revises: d9eac3448fcc
Create Date: 2026-12-07 02:30:00.000000

"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op


# revision identifiers, used by Alembic.
revision: str = 'c7e41a9b5d08'
down_revision: Union[str, Sequence[str], None] = 'd9eac3448fcc'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

_EVENTS = (
    "'started', 'submitted', 'assigned', 'item_excluded', 'cancelled', 'recount_requested', 'validated',"
    " 'day_cancelled', 'reversed', 'surplus_accepted', 'label_returned'"
)
_EVENT_CHECK = 'ck_stock_count_events_event_type_valid'
_OUTCOME_CHECK = 'ck_stock_count_labels_outcome_consistent'
_OLD_OUTCOME = (
    "(outcome IS NULL) = (outcome_quantity IS NULL) AND (outcome = 'found_justified') = (outcome_reason IS NOT NULL)"
)
_NEW_OUTCOME = (
    "(outcome IS NULL) = (outcome_quantity IS NULL)"
    " AND (outcome <> 'found_justified' OR outcome_reason IS NOT NULL)"
    " AND (outcome_reason IS NULL OR outcome IN ('found_justified', 'pot'))"
)


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column(
        'stock_count_labels', sa.Column('label_reissued', sa.Boolean(), server_default=sa.text('false'), nullable=False)
    )
    op.drop_constraint(op.f(_OUTCOME_CHECK), 'stock_count_labels', type_='check')
    op.create_check_constraint(op.f(_OUTCOME_CHECK), 'stock_count_labels', _NEW_OUTCOME)
    op.drop_constraint(op.f(_EVENT_CHECK), 'stock_count_events', type_='check')
    op.create_check_constraint(op.f(_EVENT_CHECK), 'stock_count_events', f"event_type IN ({_EVENTS}, 'pot_accepted')")


def downgrade() -> None:
    """Downgrade schema. Refuses while a pot was accepted: the old checks and the dropped column cannot hold it."""
    connection = op.get_bind()
    accepted = connection.execute(
        sa.text(
            "SELECT (SELECT count(*) FROM stock_count_events WHERE event_type = 'pot_accepted')"
            " + (SELECT count(*) FROM stock_count_labels WHERE outcome_reason IS NOT NULL AND outcome = 'pot')"
            " + (SELECT count(*) FROM stock_count_labels WHERE label_reissued)"
        )
    ).scalar_one()
    if accepted:
        raise RuntimeError(
            "Cannot downgrade: counts have pots accepted above their balance (pot_accepted events,"
            " reasons or reissued labels). Reverse those counts and remove their rows first."
        )
    op.drop_constraint(op.f(_EVENT_CHECK), 'stock_count_events', type_='check')
    op.create_check_constraint(op.f(_EVENT_CHECK), 'stock_count_events', f"event_type IN ({_EVENTS})")
    op.drop_constraint(op.f(_OUTCOME_CHECK), 'stock_count_labels', type_='check')
    op.create_check_constraint(op.f(_OUTCOME_CHECK), 'stock_count_labels', _OLD_OUTCOME)
    op.drop_column('stock_count_labels', 'label_reissued')
