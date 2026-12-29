"""inventory: create declared losses (Inventory 29)

The downgrade drops the losses: they are no part of the ledger.

Revision ID: d1f90a52c6b8
Revises: c8e4713b5a90
Create Date: 2026-12-01 22:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'd1f90a52c6b8'
down_revision: Union[str, Sequence[str], None] = 'c8e4713b5a90'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

TABLE = "stock_declared_losses"


def _fk(column: str, target: str) -> sa.ForeignKeyConstraint:
    return sa.ForeignKeyConstraint(
        [column], [f"{target}.id"], name=op.f(f"fk_{TABLE}_{column}_{target}"), ondelete="RESTRICT"
    )


def upgrade() -> None:
    op.create_table(
        TABLE,
        sa.Column("item_id", sa.UUID(), nullable=False),
        sa.Column("quantity", sa.Numeric(20, 4), nullable=False),
        sa.Column("input_quantity", sa.Numeric(14, 3), nullable=False),
        sa.Column("input_unit", sa.String(2), nullable=False),
        sa.Column("cause", sa.String(20), nullable=False),
        sa.Column("occurred_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("notes", sa.String(500), nullable=True),
        sa.Column("actor_name", sa.String(150), nullable=False),
        sa.Column("device_id", sa.String(100), nullable=True),
        sa.Column("reference_id", sa.UUID(), nullable=True),
        sa.Column("reference_code", sa.String(30), nullable=True),
        sa.Column("cancelled_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("cancelled_by", sa.UUID(), nullable=True),
        sa.Column("cancelled_by_name", sa.String(150), nullable=True),
        sa.Column("id", sa.UUID(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("company_id", sa.UUID(), nullable=False),
        sa.Column("created_by", sa.UUID(), nullable=False),
        sa.CheckConstraint("quantity > 0 AND input_quantity > 0", name=op.f(f"ck_{TABLE}_quantity_positive")),
        sa.CheckConstraint(
            "cause IN ('spoiled', 'dropped', 'contamination', 'prep_error', 'other')", name=op.f(f"ck_{TABLE}_cause_valid")
        ),
        sa.CheckConstraint(
            "(reference_id IS NULL) = (reference_code IS NULL)", name=op.f(f"ck_{TABLE}_reference_consistent")
        ),
        sa.CheckConstraint(
            "(cancelled_at IS NULL) = (cancelled_by IS NULL) AND (cancelled_at IS NULL) = (cancelled_by_name IS NULL)",
            name=op.f(f"ck_{TABLE}_cancelled_consistent"),
        ),
        _fk("company_id", "companies"),
        _fk("created_by", "users"),
        _fk("cancelled_by", "users"),
        _fk("item_id", "inventory_items"),
        sa.PrimaryKeyConstraint("id", name=op.f(f"pk_{TABLE}")),
    )
    op.create_index(op.f(f"ix_{TABLE}_company_id"), TABLE, ["company_id"])
    op.create_index("ix_stock_declared_losses_company_occurred", TABLE, ["company_id", "occurred_at"])
    op.create_index("ix_stock_declared_losses_company_item_occurred", TABLE, ["company_id", "item_id", "occurred_at"])


def downgrade() -> None:
    op.drop_table(TABLE)
