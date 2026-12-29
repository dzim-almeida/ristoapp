"""inventory: create label uses and returns (Inventory 30)

Readings of labels, what came back of them, and the "origem corrigida" mark of a lot. The downgrade
drops the readings: the ledger lines they wrote stay.

Revision ID: 9b3e6f12c8d4
Revises: 7d20b5c9e6f1
Create Date: 2026-12-01 16:20:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '9b3e6f12c8d4'
down_revision: Union[str, Sequence[str], None] = '7d20b5c9e6f1'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _fk(table: str, column: str, target: str, ondelete: str) -> sa.ForeignKeyConstraint:
    return sa.ForeignKeyConstraint(
        [column], [f"{target}.id"], name=op.f(f"fk_{table}_{column}_{target}"), ondelete=ondelete
    )


def upgrade() -> None:
    op.add_column(
        "stock_lots", sa.Column("origin_corrected", sa.Boolean(), server_default=sa.text("false"), nullable=False)
    )
    uses = "stock_label_uses"
    op.create_table(
        uses,
        sa.Column("item_id", sa.UUID(), nullable=False),
        sa.Column("lot_id", sa.UUID(), nullable=False),
        sa.Column("portion_id", sa.UUID(), nullable=False),
        sa.Column("movement_id", sa.UUID(), nullable=False),
        sa.Column("quantity", sa.Numeric(20, 4), nullable=False),
        sa.Column("actor_name", sa.String(150), nullable=False),
        sa.Column("device_id", sa.String(100), nullable=True),
        sa.Column("reference_id", sa.UUID(), nullable=True),
        sa.Column("reference_code", sa.String(30), nullable=True),
        sa.Column("corrects_use_id", sa.UUID(), nullable=True),
        sa.Column("expiry_alert", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        sa.Column("alert_seen_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("alert_seen_by_name", sa.String(150), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("clock_timestamp()"), nullable=False),
        sa.Column("id", sa.UUID(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("company_id", sa.UUID(), nullable=False),
        sa.Column("created_by", sa.UUID(), nullable=False),
        sa.CheckConstraint("quantity > 0", name=op.f("ck_stock_label_uses_quantity_positive")),
        sa.CheckConstraint(
            "(reference_id IS NULL) = (reference_code IS NULL)", name=op.f("ck_stock_label_uses_reference_consistent")
        ),
        sa.CheckConstraint(
            "(alert_seen_at IS NULL) = (alert_seen_by_name IS NULL) AND (alert_seen_at IS NULL OR expiry_alert)",
            name=op.f("ck_stock_label_uses_alert_seen_consistent"),
        ),
        _fk(uses, "item_id", "inventory_items", "CASCADE"),
        _fk(uses, "lot_id", "stock_lots", "CASCADE"),
        _fk(uses, "portion_id", "stock_lot_portions", "CASCADE"),
        _fk(uses, "movement_id", "stock_movements", "CASCADE"),
        _fk(uses, "corrects_use_id", uses, "SET NULL"),
        _fk(uses, "company_id", "companies", "RESTRICT"),
        _fk(uses, "created_by", "users", "RESTRICT"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_stock_label_uses")),
        sa.UniqueConstraint("movement_id", name="uq_stock_label_uses_movement"),
    )
    op.create_index(op.f("ix_stock_label_uses_company_id"), uses, ["company_id"])
    op.create_index("ix_stock_label_uses_lot_created", uses, ["lot_id", "created_at"])
    op.create_index("ix_stock_label_uses_portion_created", uses, ["portion_id", "created_at"])
    op.create_index("ix_stock_label_uses_company_created", uses, ["company_id", "created_at"])
    op.create_index(
        "ix_stock_label_uses_company_reference",
        uses,
        ["company_id", "reference_id"],
        postgresql_where=sa.text("reference_id IS NOT NULL"),
    )
    op.create_index(
        "ix_stock_label_uses_unseen_alert",
        uses,
        ["company_id"],
        postgresql_where=sa.text("expiry_alert AND alert_seen_at IS NULL"),
    )

    returns = "stock_label_returns"
    op.create_table(
        returns,
        sa.Column("use_id", sa.UUID(), nullable=False),
        sa.Column("movement_id", sa.UUID(), nullable=False),
        sa.Column("kind", sa.String(10), nullable=False),
        sa.Column("quantity", sa.Numeric(20, 4), nullable=False),
        sa.Column("leftover_portion_id", sa.UUID(), nullable=True),
        sa.Column("justification", sa.String(500), nullable=True),
        sa.Column("actor_name", sa.String(150), nullable=False),
        sa.Column("device_id", sa.String(100), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("clock_timestamp()"), nullable=False),
        sa.Column("id", sa.UUID(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("company_id", sa.UUID(), nullable=False),
        sa.Column("created_by", sa.UUID(), nullable=False),
        sa.CheckConstraint("quantity > 0", name=op.f("ck_stock_label_returns_quantity_positive")),
        sa.CheckConstraint("kind IN ('return', 'leftover')", name=op.f("ck_stock_label_returns_kind_valid")),
        sa.CheckConstraint(
            "(kind = 'leftover') = (leftover_portion_id IS NOT NULL)",
            name=op.f("ck_stock_label_returns_leftover_consistent"),
        ),
        _fk(returns, "use_id", uses, "CASCADE"),
        _fk(returns, "movement_id", "stock_movements", "CASCADE"),
        _fk(returns, "leftover_portion_id", "stock_lot_portions", "CASCADE"),
        _fk(returns, "company_id", "companies", "RESTRICT"),
        _fk(returns, "created_by", "users", "RESTRICT"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_stock_label_returns")),
        sa.UniqueConstraint("movement_id", name="uq_stock_label_returns_movement"),
    )
    op.create_index(op.f("ix_stock_label_returns_company_id"), returns, ["company_id"])
    op.create_index("ix_stock_label_returns_use", returns, ["use_id", "created_at"])
    op.create_index("ix_stock_label_returns_company_created", returns, ["company_id", "created_at"])
    op.create_index(
        "uq_stock_label_returns_leftover",
        returns,
        ["use_id"],
        unique=True,
        postgresql_where=sa.text("kind = 'leftover'"),
    )


def downgrade() -> None:
    op.drop_table("stock_label_returns")
    op.drop_table("stock_label_uses")
    op.drop_column("stock_lots", "origin_corrected")
