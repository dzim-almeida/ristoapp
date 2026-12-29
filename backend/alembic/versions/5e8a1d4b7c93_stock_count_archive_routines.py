"""stock_count archive routines

Stock-Count 53 (remodeling decision 184): every routine is archived by this data migration; nothing is
deleted (Pr4), the routine, the group and the count tables stay as the history of the old counts. The
downgrade does nothing on purpose: archiving is a product decision and a schema rollback does not undo it;
to revert it by hand, set `archived_at = NULL` (ADR-004 §7).

Revision ID: 5e8a1d4b7c93
Revises: 3c9d2e51a7b4
Create Date: 2026-12-21 17:10:00.000000

"""
from typing import Sequence, Union

from alembic import op


# revision identifiers, used by Alembic.
revision: str = '5e8a1d4b7c93'
down_revision: Union[str, Sequence[str], None] = '3c9d2e51a7b4'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Archive every routine that is not archived yet."""
    op.execute("UPDATE stock_count_routines SET archived_at = now() WHERE archived_at IS NULL")


def downgrade() -> None:
    """A no-op: the archive is not undone by a schema rollback (revert by hand with `archived_at = NULL`)."""
    pass
