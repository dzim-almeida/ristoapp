"""transactions: extend stock_movements (reason, notes, actor_name, balance_after)

Existing lines get actor_name and balance_after here, with only the UPDATE guard switched off
inside this migration's transaction (Transactions decision 7.1). The application never
switches triggers off.

Revision ID: 04a352bde6ae
Revises: 931f7e0fb0e8
Create Date: 2026-10-13 20:31:04.863119

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '04a352bde6ae'
down_revision: Union[str, Sequence[str], None] = '931f7e0fb0e8'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


BACKFILL = """
ALTER TABLE stock_movements DISABLE TRIGGER stock_movements_no_update;

UPDATE stock_movements AS m SET actor_name = u.name
FROM users AS u WHERE u.id = m.created_by;

UPDATE stock_movements AS m SET balance_after = running.balance
FROM (
  SELECT id, SUM(quantity) OVER (PARTITION BY item_id ORDER BY entry_number) AS balance
  FROM stock_movements
) AS running
WHERE running.id = m.id;

ALTER TABLE stock_movements ENABLE TRIGGER stock_movements_no_update;
"""

CHECK_BACKFILL = """
DO $$
BEGIN
  IF EXISTS (
    SELECT 1
    FROM (
      SELECT DISTINCT ON (item_id) item_id, balance_after
      FROM stock_movements ORDER BY item_id, entry_number DESC
    ) AS last
    JOIN (SELECT item_id, SUM(quantity) AS total FROM stock_movements GROUP BY item_id) AS sums
      USING (item_id)
    WHERE last.balance_after <> sums.total
  ) THEN
    RAISE EXCEPTION 'balance_after backfill does not match the ledger sums';
  END IF;
END
$$;
"""


def upgrade() -> None:
    op.add_column("stock_movements", sa.Column("reason", sa.String(500), nullable=True))
    op.add_column("stock_movements", sa.Column("notes", sa.String(1000), nullable=True))
    op.add_column("stock_movements", sa.Column("actor_name", sa.String(150), nullable=True))
    op.add_column("stock_movements", sa.Column("balance_after", sa.Numeric(20, 4), nullable=True))
    op.execute(BACKFILL)
    op.execute(CHECK_BACKFILL)
    op.alter_column("stock_movements", "actor_name", nullable=False)
    op.alter_column("stock_movements", "balance_after", nullable=False)
    op.create_check_constraint("balance_after_not_negative", "stock_movements", "balance_after >= 0")
    # One reversal per line, even under concurrency (decisions 6 and 11)
    op.create_index(
        "uq_stock_movements_reversal_of_id",
        "stock_movements",
        ["reversal_of_id"],
        unique=True,
        postgresql_where=sa.text("reversal_of_id IS NOT NULL"),
    )
    # History and cards by period (decisions 26 and 27)
    op.create_index("ix_stock_movements_company_created", "stock_movements", ["company_id", "created_at"])


def downgrade() -> None:
    op.drop_index("ix_stock_movements_company_created", table_name="stock_movements")
    op.drop_index("uq_stock_movements_reversal_of_id", table_name="stock_movements")
    op.drop_constraint(op.f("ck_stock_movements_balance_after_not_negative"), "stock_movements", type_="check")
    for column in ("balance_after", "actor_name", "notes", "reason"):
        op.drop_column("stock_movements", column)
