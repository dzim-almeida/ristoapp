"""stock count: add item markers and labels (Stock-Count 15)

The marker of each round (stock at the first save) and the labels of a count. The old rounds keep
only their reference. The downgrade drops the readings of labels.

Revision ID: b5d82a6f3e17
Revises: 9b3e6f12c8d4
Create Date: 2026-12-01 20:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'b5d82a6f3e17'
down_revision: Union[str, Sequence[str], None] = '9b3e6f12c8d4'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

ROUNDS = "stock_count_rounds"
LABELS = "stock_count_labels"


def _fk(column: str, target: str, ondelete: str) -> sa.ForeignKeyConstraint:
    return sa.ForeignKeyConstraint(
        [column], [f"{target}.id"], name=op.f(f"fk_{LABELS}_{column}_{target}"), ondelete=ondelete
    )


def upgrade() -> None:
    op.add_column(ROUNDS, sa.Column("marker_balance", sa.Numeric(20, 4), nullable=True))
    op.add_column(ROUNDS, sa.Column("marker_average_cost", sa.Numeric(20, 8), nullable=True))
    op.add_column(ROUNDS, sa.Column("marker_unlotted", sa.Numeric(20, 4), nullable=True))
    op.add_column(ROUNDS, sa.Column("marker_entry", sa.BigInteger(), nullable=True))
    op.add_column(ROUNDS, sa.Column("marked_at", sa.DateTime(timezone=True), nullable=True))
    op.create_check_constraint(
        op.f("ck_stock_count_rounds_marker_consistent"),
        ROUNDS,
        "(marked_at IS NULL) = (marker_balance IS NULL) AND (marked_at IS NULL) = (marker_entry IS NULL)"
        " AND (marked_at IS NOT NULL OR (marker_average_cost IS NULL AND marker_unlotted IS NULL))",
    )
    op.create_table(
        LABELS,
        sa.Column("round_id", sa.UUID(), nullable=False),
        sa.Column("portion_id", sa.UUID(), nullable=False),
        sa.Column("lot_id", sa.UUID(), nullable=False),
        sa.Column("lot_code", sa.String(30), nullable=False),
        sa.Column("number", sa.Integer(), nullable=False),
        sa.Column("label", sa.String(120), nullable=False),
        sa.Column("label_code", sa.String(120), nullable=False),
        sa.Column("portioning", sa.String(10), nullable=False),
        sa.Column("quantity", sa.Numeric(20, 4), nullable=False),
        sa.Column("expected", sa.Boolean(), nullable=False),
        sa.Column("read_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("read_by", sa.UUID(), nullable=True),
        sa.Column("read_by_name", sa.String(150), nullable=True),
        sa.Column("was_used", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        sa.Column("weight", sa.Numeric(20, 4), nullable=True),
        sa.Column("pot_reference", sa.Numeric(20, 4), nullable=True),
        sa.Column("id", sa.UUID(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("company_id", sa.UUID(), nullable=False),
        sa.CheckConstraint("portioning IN ('whole', 'portions')", name=op.f("ck_stock_count_labels_portioning_valid")),
        sa.CheckConstraint("quantity >= 0", name=op.f("ck_stock_count_labels_quantity_not_negative")),
        sa.CheckConstraint("expected OR read_at IS NOT NULL", name=op.f("ck_stock_count_labels_expected_or_read")),
        sa.CheckConstraint(
            "(read_at IS NULL) = (read_by IS NULL) AND (read_at IS NULL) = (read_by_name IS NULL)",
            name=op.f("ck_stock_count_labels_reading_consistent"),
        ),
        sa.CheckConstraint(
            "(weight IS NULL) = (pot_reference IS NULL)"
            " AND (weight IS NOT NULL) = (portioning = 'whole' AND read_at IS NOT NULL)",
            name=op.f("ck_stock_count_labels_weight_consistent"),
        ),
        sa.CheckConstraint("weight >= 0", name=op.f("ck_stock_count_labels_weight_not_negative")),
        sa.CheckConstraint("NOT was_used OR read_at IS NOT NULL", name=op.f("ck_stock_count_labels_was_used_read")),
        _fk("company_id", "companies", "RESTRICT"),
        _fk("round_id", "stock_count_rounds", "CASCADE"),
        _fk("portion_id", "stock_lot_portions", "CASCADE"),
        _fk("lot_id", "stock_lots", "CASCADE"),
        _fk("read_by", "users", "RESTRICT"),
        sa.PrimaryKeyConstraint("id", name=op.f(f"pk_{LABELS}")),
        sa.UniqueConstraint("round_id", "portion_id", name="uq_stock_count_labels_round_portion"),
    )
    op.create_index(op.f("ix_stock_count_labels_company_id"), LABELS, ["company_id"])
    op.create_index(op.f("ix_stock_count_labels_portion_id"), LABELS, ["portion_id"])
    op.create_index(op.f("ix_stock_count_labels_lot_id"), LABELS, ["lot_id"])


def downgrade() -> None:
    op.drop_table(LABELS)
    op.drop_constraint(op.f("ck_stock_count_rounds_marker_consistent"), ROUNDS, type_="check")
    for column in ("marked_at", "marker_entry", "marker_unlotted", "marker_average_cost", "marker_balance"):
        op.drop_column(ROUNDS, column)
