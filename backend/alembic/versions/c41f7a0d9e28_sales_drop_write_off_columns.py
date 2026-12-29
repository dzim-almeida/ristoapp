"""sales: drop the write-off columns and the shortfall resolutions (Sales 20)

The sales only compare (count decision 118): a posting keeps what the recipes expected and
nothing of the stock. The downgrade brings the columns back as if nothing had been written off;
the old resolutions do not come back (demonstration data only).

Revision ID: c41f7a0d9e28
Revises: 5a09cf00f85f
Create Date: 2026-12-01 14:50:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'c41f7a0d9e28'
down_revision: Union[str, Sequence[str], None] = '5a09cf00f85f'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


LINES = "sale_posting_lines"
WRITE_OFF_CHECKS = (
    "posted_not_negative",
    "balance_after_not_negative",
    "shortfall_is_the_rest",
    "resolved_within_shortfall",
    "shortfall_with_reason",
    "shortfall_reason_valid",
)


def upgrade() -> None:
    op.drop_index(op.f("ix_sale_shortfall_resolutions_posting_line_id"), table_name="sale_shortfall_resolutions")
    op.drop_index(op.f("ix_sale_shortfall_resolutions_company_id"), table_name="sale_shortfall_resolutions")
    op.drop_table("sale_shortfall_resolutions")
    for name in WRITE_OFF_CHECKS:
        op.drop_constraint(op.f(f"ck_sale_posting_lines_{name}"), LINES, type_="check")
    for column in ("posted", "shortfall", "resolved_quantity", "balance_after", "shortfall_reason", "cancelled_at"):
        op.drop_column(LINES, column)
    op.create_check_constraint("total_value_not_negative", LINES, "total_value >= 0")


def downgrade() -> None:
    op.drop_constraint(op.f("ck_sale_posting_lines_total_value_not_negative"), LINES, type_="check")
    op.add_column(LINES, sa.Column("posted", sa.Numeric(20, 4), server_default=sa.text("0"), nullable=False))
    op.add_column(LINES, sa.Column("shortfall", sa.Numeric(20, 4), nullable=True))
    op.add_column(LINES, sa.Column("resolved_quantity", sa.Numeric(20, 4), server_default=sa.text("0"), nullable=False))
    op.add_column(LINES, sa.Column("balance_after", sa.Numeric(20, 4), server_default=sa.text("0"), nullable=False))
    op.add_column(LINES, sa.Column("shortfall_reason", sa.String(20), nullable=True))
    op.add_column(LINES, sa.Column("cancelled_at", sa.DateTime(timezone=True), nullable=True))
    op.execute(
        "UPDATE sale_posting_lines AS l SET shortfall = l.requested, shortfall_reason = 'NO_STOCK',"
        " cancelled_at = p.reversed_at FROM sale_postings AS p WHERE p.id = l.posting_id"
    )
    op.alter_column(LINES, "shortfall", nullable=False)
    op.alter_column(LINES, "posted", server_default=None)
    op.alter_column(LINES, "balance_after", server_default=None)
    op.create_check_constraint("posted_not_negative", LINES, "posted >= 0")
    op.create_check_constraint("balance_after_not_negative", LINES, "balance_after >= 0")
    op.create_check_constraint("shortfall_is_the_rest", LINES, "shortfall = requested - posted")
    op.create_check_constraint(
        "resolved_within_shortfall", LINES, "resolved_quantity >= 0 AND resolved_quantity <= shortfall"
    )
    op.create_check_constraint("shortfall_with_reason", LINES, "(shortfall = 0) = (shortfall_reason IS NULL)")
    op.create_check_constraint(
        "shortfall_reason_valid", LINES, "shortfall_reason IS NULL OR shortfall_reason IN ('NO_STOCK', 'ONLY_EXPIRED')"
    )
    op.create_table(
        "sale_shortfall_resolutions",
        sa.Column("posting_line_id", sa.UUID(), nullable=False),
        sa.Column("quantity", sa.Numeric(20, 4), nullable=False),
        sa.Column("total_value", sa.Numeric(14, 2), nullable=False),
        sa.Column("resolved_by_name", sa.String(150), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("id", sa.UUID(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("company_id", sa.UUID(), nullable=False),
        sa.Column("created_by", sa.UUID(), nullable=False),
        sa.CheckConstraint("quantity > 0", name=op.f("ck_sale_shortfall_resolutions_quantity_positive")),
        sa.ForeignKeyConstraint(
            ["company_id"], ["companies.id"], name=op.f("fk_sale_shortfall_resolutions_company_id_companies"), ondelete="RESTRICT"
        ),
        sa.ForeignKeyConstraint(
            ["created_by"], ["users.id"], name=op.f("fk_sale_shortfall_resolutions_created_by_users"), ondelete="RESTRICT"
        ),
        sa.ForeignKeyConstraint(
            ["posting_line_id"],
            ["sale_posting_lines.id"],
            name=op.f("fk_sale_shortfall_resolutions_posting_line_id_sale_posting_lines"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_sale_shortfall_resolutions")),
    )
    op.create_index(
        op.f("ix_sale_shortfall_resolutions_company_id"), "sale_shortfall_resolutions", ["company_id"], unique=False
    )
    op.create_index(
        op.f("ix_sale_shortfall_resolutions_posting_line_id"), "sale_shortfall_resolutions", ["posting_line_id"], unique=False
    )
