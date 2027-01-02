"""auth: mark the company owner

Adds `company_members.is_owner` (ADR-002), marks the owner of the existing companies and lets the
database keep at most one owner per company, always an active admin.

Revision ID: 39023720fef9
Revises: cb5e74e014fd
Create Date: 2027-01-02 12:47:26.044010

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '39023720fef9'
down_revision: Union[str, Sequence[str], None] = 'cb5e74e014fd'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


# Both rows got now() in the signup transaction, so only the founder's membership has the time of
# the company. No match, or more than one: the company stays without an owner (runbook), never guessed.
BACKFILL_OWNERS_SQL = """
UPDATE company_members AS m SET is_owner = true
FROM companies AS c
WHERE c.id = m.company_id
  AND m.created_at = c.created_at
  AND m.role = 'admin' AND m.is_active
  AND (SELECT count(*) FROM company_members AS o
       WHERE o.company_id = c.id AND o.created_at = c.created_at) = 1
"""


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column(
        'company_members',
        sa.Column('is_owner', sa.Boolean(), server_default=sa.text('false'), nullable=False),
    )
    op.execute(sa.text(BACKFILL_OWNERS_SQL))
    op.create_check_constraint(
        op.f('ck_company_members_owner_is_active_admin'),
        'company_members',
        "NOT is_owner OR (role = 'admin' AND is_active)",
    )
    op.create_index(
        'uq_company_members_owner',
        'company_members',
        ['company_id'],
        unique=True,
        postgresql_where=sa.text('is_owner'),
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_index('uq_company_members_owner', table_name='company_members')
    op.drop_constraint(op.f('ck_company_members_owner_is_active_admin'), 'company_members', type_='check')
    op.drop_column('company_members', 'is_owner')
