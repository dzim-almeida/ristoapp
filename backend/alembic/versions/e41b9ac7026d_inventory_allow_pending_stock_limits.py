"""Allow imported inventory items to defer stock limits."""

from alembic import op

revision = "e41b9ac7026d"
down_revision = "6eefddedecbd"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Existing CHECK constraints still reject negative limits and reversed complete pairs.
    op.alter_column("inventory_items", "min_stock", nullable=True)
    op.alter_column("inventory_items", "max_stock", nullable=True)


def downgrade() -> None:
    # PostgreSQL refuses this downgrade while any limit is pending.
    op.alter_column("inventory_items", "max_stock", nullable=False)
    op.alter_column("inventory_items", "min_stock", nullable=False)
