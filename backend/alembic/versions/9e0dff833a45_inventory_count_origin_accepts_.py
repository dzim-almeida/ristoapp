"""inventory: count origin accepts discarded labels (Stock-Count 16, Revision 8 D4; decision 171)

The validation of a count discards a label not found by writing a `waste` line with the reference of
the count (so that the reversal of the count undoes it). `count_origin_types` only accepted
`count_consumption`, `count_surplus` and `reversal` with the `stock_count` origin: it now accepts
`waste` too. The downgrade refuses while such a line exists (the ledger never loses lines).

Revision ID: 9e0dff833a45
Revises: 92cabb983d32
Create Date: 2026-12-06 23:10:00.000000

"""
from typing import Sequence, Union

from alembic import op


# revision identifiers, used by Alembic.
revision: str = '9e0dff833a45'
down_revision: Union[str, Sequence[str], None] = '92cabb983d32'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

def _replace(types: str) -> None:
    op.drop_constraint(op.f("ck_stock_movements_count_origin_types"), "stock_movements", type_="check")
    op.create_check_constraint(
        "count_origin_types",
        "stock_movements",
        f"origin IS DISTINCT FROM 'stock_count' OR movement_type IN ({types})",
    )


def upgrade() -> None:
    _replace("'count_consumption', 'count_surplus', 'waste', 'reversal'")


def downgrade() -> None:
    # The ledger never loses lines (AGENT.md §6.3): refuse while a discarded label exists
    op.execute(
        """
        DO $$
        BEGIN
            IF EXISTS (SELECT 1 FROM stock_movements WHERE origin = 'stock_count' AND movement_type = 'waste') THEN
                RAISE EXCEPTION 'stock_movements has discarded-label lines of a count: the downgrade would erase ledger history';
            END IF;
        END
        $$;
        """
    )
    _replace("'count_consumption', 'count_surplus', 'reversal'")
