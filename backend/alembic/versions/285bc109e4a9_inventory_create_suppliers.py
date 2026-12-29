"""inventory: create suppliers

Revision ID: 285bc109e4a9
Revises: da9b1aaa41cd
Create Date: 2026-12-18 16:42:32.626991

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '285bc109e4a9'
down_revision: Union[str, Sequence[str], None] = 'da9b1aaa41cd'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table('suppliers',
    sa.Column('name', sa.String(length=120), nullable=False),
    sa.Column('normalized_name', sa.String(length=120), nullable=False),
    sa.Column('description', sa.String(length=500), nullable=True),
    sa.Column('is_active', sa.Boolean(), server_default=sa.text('true'), nullable=False),
    sa.Column('id', sa.UUID(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('company_id', sa.UUID(), nullable=False),
    sa.Column('created_by', sa.UUID(), nullable=False),
    sa.CheckConstraint("name <> ''", name=op.f('ck_suppliers_name_not_blank')),
    sa.ForeignKeyConstraint(['company_id'], ['companies.id'], name=op.f('fk_suppliers_company_id_companies'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['created_by'], ['users.id'], name=op.f('fk_suppliers_created_by_users'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_suppliers')),
    sa.UniqueConstraint('company_id', 'id', name='uq_suppliers_company_id'),
    sa.UniqueConstraint('company_id', 'normalized_name', name='uq_suppliers_company_normalized_name')
    )
    op.create_index(op.f('ix_suppliers_company_id'), 'suppliers', ['company_id'], unique=False)
    op.create_table('supplier_vendors',
    sa.Column('supplier_id', sa.UUID(), nullable=False),
    sa.Column('name', sa.String(length=150), nullable=False),
    sa.Column('normalized_name', sa.String(length=150), nullable=False),
    sa.Column('phone', sa.String(length=11), nullable=False),
    sa.Column('is_primary', sa.Boolean(), server_default=sa.text('false'), nullable=False),
    sa.Column('id', sa.UUID(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('company_id', sa.UUID(), nullable=False),
    sa.Column('created_by', sa.UUID(), nullable=False),
    sa.CheckConstraint("name <> ''", name=op.f('ck_supplier_vendors_name_not_blank')),
    sa.CheckConstraint("phone ~ '^[0-9]{10,11}$'", name=op.f('ck_supplier_vendors_phone_digits')),
    sa.ForeignKeyConstraint(['company_id', 'supplier_id'], ['suppliers.company_id', 'suppliers.id'], name='fk_supplier_vendors_supplier_suppliers', ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['company_id'], ['companies.id'], name=op.f('fk_supplier_vendors_company_id_companies'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['created_by'], ['users.id'], name=op.f('fk_supplier_vendors_created_by_users'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_supplier_vendors'))
    )
    op.create_index(op.f('ix_supplier_vendors_company_id'), 'supplier_vendors', ['company_id'], unique=False)
    op.create_index(op.f('ix_supplier_vendors_supplier_id'), 'supplier_vendors', ['supplier_id'], unique=False)
    op.create_index('uq_supplier_vendors_primary', 'supplier_vendors', ['supplier_id'], unique=True, postgresql_where=sa.text('is_primary'))


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_index('uq_supplier_vendors_primary', table_name='supplier_vendors', postgresql_where=sa.text('is_primary'))
    op.drop_index(op.f('ix_supplier_vendors_supplier_id'), table_name='supplier_vendors')
    op.drop_index(op.f('ix_supplier_vendors_company_id'), table_name='supplier_vendors')
    op.drop_table('supplier_vendors')
    op.drop_index(op.f('ix_suppliers_company_id'), table_name='suppliers')
    op.drop_table('suppliers')
