"""auth: add company profile (Auth 18; settings decisions 14, 17, 30 and 40)

Corporate name becomes required and trade name optional; companies gain a business phone
and a structured address. Existing companies get the trade name as corporate name.

Revision ID: 8ce04bd30f32
Revises: 6eefddedecbd
Create Date: 2026-12-01 18:42:41.583674

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '8ce04bd30f32'
down_revision: Union[str, Sequence[str], None] = '6eefddedecbd'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


ADDRESS_COLUMNS = (
    ("address_zip_code", 8),
    ("address_street", 150),
    ("address_number", 20),
    ("address_complement", 100),
    ("address_district", 100),
    ("address_city", 100),
    ("address_state", 2),
)

# Frozen copy of the model's constraints: a migration never imports application code
STATE_VALUES = "'AC', 'AL', 'AM', 'AP', 'BA', 'CE', 'DF', 'ES', 'GO', 'MA', 'MG', 'MS', 'MT', 'PA', 'PB', 'PE', 'PI', 'PR', 'RJ', 'RN', 'RO', 'RR', 'RS', 'SC', 'SE', 'SP', 'TO'"
ADDRESS_COMPLETE = (
    "(address_zip_code IS NULL AND address_street IS NULL AND address_number IS NULL AND address_district IS NULL AND address_city IS NULL AND address_state IS NULL) OR (address_zip_code IS NOT NULL AND address_street IS NOT NULL AND address_number IS NOT NULL AND address_district IS NOT NULL AND address_city IS NOT NULL AND address_state IS NOT NULL)"
)

GUARD_DOWNGRADE = """
DO $$
BEGIN
  IF EXISTS (SELECT 1 FROM companies WHERE trade_name IS NULL) THEN
    RAISE EXCEPTION 'companies without trade_name; fill it before downgrading';
  END IF;
END $$;
"""


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column('companies', sa.Column('phone', sa.String(length=20), nullable=True))
    for name, length in ADDRESS_COLUMNS:
        op.add_column('companies', sa.Column(name, sa.String(length=length), nullable=True))

    # Decision 30: the current trade name becomes the corporate name
    op.execute(
        sa.text("UPDATE companies SET corporate_name = trade_name WHERE corporate_name IS NULL")
    )
    op.alter_column('companies', 'corporate_name',
               existing_type=sa.VARCHAR(length=200),
               nullable=False)
    op.alter_column('companies', 'trade_name',
               existing_type=sa.VARCHAR(length=150),
               nullable=True)

    op.create_check_constraint(
        op.f('ck_companies_phone_digits'), 'companies', "phone ~ '^[0-9]{10,11}$'"
    )
    op.create_check_constraint(
        op.f('ck_companies_address_zip_code_digits'),
        'companies',
        "address_zip_code ~ '^[0-9]{8}$'",
    )
    op.create_check_constraint(
        op.f('ck_companies_address_state_valid'),
        'companies',
        f"address_state IN ({STATE_VALUES})",
    )
    op.create_check_constraint(
        op.f('ck_companies_address_complete'), 'companies', ADDRESS_COMPLETE
    )


def downgrade() -> None:
    """Downgrade schema."""
    # Never invents a trade name nor deletes data: stop before changing anything
    op.execute(sa.text(GUARD_DOWNGRADE))

    for name in (
        'ck_companies_address_complete',
        'ck_companies_address_state_valid',
        'ck_companies_address_zip_code_digits',
        'ck_companies_phone_digits',
    ):
        op.drop_constraint(op.f(name), 'companies', type_='check')
    for name, _ in reversed(ADDRESS_COLUMNS):
        op.drop_column('companies', name)
    op.drop_column('companies', 'phone')

    op.alter_column('companies', 'trade_name',
               existing_type=sa.VARCHAR(length=150),
               nullable=False)
    op.alter_column('companies', 'corporate_name',
               existing_type=sa.VARCHAR(length=200),
               nullable=True)
