"""inventory: rename system group (Inventory 70 §6.1; ADR-005)

The system group of the produced items, "Produção", becomes "Preparos" in every company. A common
group that already has the new name moves aside to "{name} (comprados)", as Inventory 46 did with
"Produção". Data only and idempotent; no audit entry, which needs a person (D4).

The downgrade gives the system group its old name back; the common group stays renamed.

Revision ID: d953578246e2
Revises: 6b805a432c9b
Create Date: 2026-12-30

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = 'd953578246e2'
down_revision: Union[str, Sequence[str], None] = '6b805a432c9b'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

# " (comprados)", or " (comprados 2)", " (comprados 3)"... when the company already has it
_SUFFIX = "' (comprados' || CASE WHEN n = 1 THEN '' ELSE ' ' || n END || ')'"

UPGRADE_STEPS: tuple[str, ...] = (
    # First the common group: the unique name would refuse the other order
    f"""
    UPDATE inventory_groups g
    SET name = g.name || free.suffix, normalized_name = 'preparos' || free.suffix, updated_at = now()
    FROM (
        SELECT common.id, (
            SELECT {_SUFFIX}
            FROM generate_series(1, 100) AS n
            WHERE NOT EXISTS (
                SELECT 1 FROM inventory_groups other
                WHERE other.company_id = common.company_id
                  AND other.normalized_name = 'preparos' || {_SUFFIX}
            )
            ORDER BY n
            LIMIT 1
        ) AS suffix
        FROM inventory_groups common
        WHERE NOT common.is_system AND common.normalized_name = 'preparos'
    ) AS free
    WHERE g.id = free.id
    """,
    """
    UPDATE inventory_groups SET name = 'Preparos', normalized_name = 'preparos', updated_at = now()
    WHERE is_system AND name <> 'Preparos'
    """,
)

DOWNGRADE_STEPS: tuple[str, ...] = (
    """
    UPDATE inventory_groups SET name = 'Produção', normalized_name = 'producao', updated_at = now()
    WHERE is_system
    """,
)


def upgrade() -> None:
    for step in UPGRADE_STEPS:
        op.execute(sa.text(step))


def downgrade() -> None:
    for step in DOWNGRADE_STEPS:
        op.execute(sa.text(step))
