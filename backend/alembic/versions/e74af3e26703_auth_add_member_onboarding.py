"""auth: add member onboarding

Revision ID: e74af3e26703
Revises: 337a542d3fe4
Create Date: 2026-10-01 15:50:45.269351

Temporary password columns in users and one company per employee (Spec 13, ADR-001).
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'e74af3e26703'
down_revision: Union[str, Sequence[str], None] = '337a542d3fe4'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    # 1. Stop with a clear message instead of a bare constraint error. Nothing is
    #    deleted: duplicated memberships must be resolved by a person (ADR-001).
    op.execute(sa.text("""
        DO $$
        BEGIN
            IF EXISTS (
                SELECT 1 FROM company_members GROUP BY user_id HAVING count(*) > 1
            ) THEN
                RAISE EXCEPTION 'company_members has users with more than one membership; '
                                'resolve them before applying uq_company_members_user_id (ADR-001)';
            END IF;
        END $$;
    """))

    # 2. Columns. The server default fills existing rows (they keep no pending password).
    op.add_column('users', sa.Column('must_change_password', sa.Boolean(), server_default=sa.text('false'), nullable=False))
    op.add_column('users', sa.Column('temporary_password_expires_at', sa.DateTime(timezone=True), nullable=True))
    op.add_column('users', sa.Column('temporary_password_issued_at', sa.DateTime(timezone=True), nullable=True))
    op.add_column('users', sa.Column('temporary_password_issued_by', sa.UUID(), nullable=True))

    # 3. Foreign key to the admin who issued the password.
    op.create_foreign_key(
        op.f('fk_users_temporary_password_issued_by_users'),
        'users', 'users', ['temporary_password_issued_by'], ['id'], ondelete='SET NULL',
    )

    # 4. Constraints.
    op.create_check_constraint(
        op.f('ck_users_temporary_password_expiry'),
        'users',
        'must_change_password = (temporary_password_expires_at IS NOT NULL)',
    )
    op.create_check_constraint(
        op.f('ck_users_temporary_password_issued'),
        'users',
        'NOT must_change_password OR temporary_password_issued_at IS NOT NULL',
    )
    op.create_unique_constraint(op.f('uq_company_members_user_id'), 'company_members', ['user_id'])


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_constraint(op.f('uq_company_members_user_id'), 'company_members', type_='unique')
    op.drop_constraint(op.f('ck_users_temporary_password_issued'), 'users', type_='check')
    op.drop_constraint(op.f('ck_users_temporary_password_expiry'), 'users', type_='check')
    op.drop_constraint(op.f('fk_users_temporary_password_issued_by_users'), 'users', type_='foreignkey')
    op.drop_column('users', 'temporary_password_issued_by')
    op.drop_column('users', 'temporary_password_issued_at')
    op.drop_column('users', 'temporary_password_expires_at')
    op.drop_column('users', 'must_change_password')
