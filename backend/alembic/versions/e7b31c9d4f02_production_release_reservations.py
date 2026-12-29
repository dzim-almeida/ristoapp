"""production: release the reservations (Production 20)

The causes of a loss become those of a declared loss. An order no longer reserves: the active reservations of the orders still open are released, so they
complete as any other. The downgrade does not bring them back.

Revision ID: e7b31c9d4f02
Revises: d1f90a52c6b8
Create Date: 2026-12-01 23:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'e7b31c9d4f02'
down_revision: Union[str, Sequence[str], None] = 'd1f90a52c6b8'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


OLD = ("burn", "contamination", "weighing_error", "other")
NEW = ("spoiled", "dropped", "prep_error")  # the five of a declared loss, with two of the old


def _categories(values: tuple[str, ...]) -> None:
    name = op.f("ck_production_orders_loss_category_valid")
    op.drop_constraint(name, "production_orders", type_="check")
    listed = ", ".join(f"'{value}'" for value in values)
    op.create_check_constraint(name, "production_orders", f"loss_category IS NULL OR loss_category IN ({listed})")


def upgrade() -> None:
    op.add_column("production_orders", sa.Column("real_missing_cost", sa.Boolean(), nullable=True))
    _categories(OLD + NEW)
    op.execute("UPDATE stock_reservations SET status = 'released', settled_at = now() WHERE status = 'active'")


def downgrade() -> None:
    _categories(OLD)
    op.drop_column("production_orders", "real_missing_cost")
