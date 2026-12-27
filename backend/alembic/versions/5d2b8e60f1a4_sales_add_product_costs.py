"""sales: add product costs (Sales 23)

`sale_posting_products` keeps what each product sold cost and its menu price at the confirmation.
The three columns are born null and stay null on the old postings: the cost of today is not the one
of that day. The downgrade loses the costs recorded, which cannot be computed again.

Revision ID: 5d2b8e60f1a4
Revises: 9c1e5a7f3b28
Create Date: 2026-12-27 12:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '5d2b8e60f1a4'
down_revision: Union[str, Sequence[str], None] = '9c1e5a7f3b28'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("sale_posting_products", sa.Column("unit_cost", sa.Numeric(precision=20, scale=8), nullable=True))
    op.add_column("sale_posting_products", sa.Column("menu_price", sa.Numeric(precision=12, scale=2), nullable=True))
    op.add_column("sale_posting_products", sa.Column("missing_cost", sa.Boolean(), nullable=True))
    op.create_check_constraint(
        "cost_columns_consistent",
        "sale_posting_products",
        "(unit_cost IS NULL AND menu_price IS NULL AND missing_cost IS NULL)"
        " OR (unit_cost IS NOT NULL AND unit_cost >= 0 AND missing_cost IS NOT NULL"
        " AND ((target_kind = 'recipe' AND menu_price IS NOT NULL AND menu_price > 0)"
        " OR (target_kind = 'resale_item' AND menu_price IS NULL)))",
    )


def downgrade() -> None:
    op.drop_constraint(
        op.f("ck_sale_posting_products_cost_columns_consistent"), "sale_posting_products", type_="check"
    )
    op.drop_column("sale_posting_products", "missing_cost")
    op.drop_column("sale_posting_products", "menu_price")
    op.drop_column("sale_posting_products", "unit_cost")
