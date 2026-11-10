"""inventory: create lot label prints (Inventory 19; production decision 77)

One row per label sent to print: who asked and when.

Revision ID: f0803b682216
Revises: 1c57deeacbe3
Create Date: 2026-11-05 18:50:28.326326

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'f0803b682216'
down_revision: Union[str, Sequence[str], None] = '1c57deeacbe3'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table('stock_lot_label_prints',
    sa.Column('lot_id', sa.UUID(), nullable=False),
    sa.Column('portion_id', sa.UUID(), nullable=False),
    sa.Column('printed_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('printed_by_name', sa.String(length=150), nullable=False),
    sa.Column('id', sa.UUID(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('company_id', sa.UUID(), nullable=False),
    sa.Column('created_by', sa.UUID(), nullable=False),
    sa.ForeignKeyConstraint(['company_id'], ['companies.id'], name=op.f('fk_stock_lot_label_prints_company_id_companies'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['created_by'], ['users.id'], name=op.f('fk_stock_lot_label_prints_created_by_users'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['lot_id'], ['stock_lots.id'], name=op.f('fk_stock_lot_label_prints_lot_id_stock_lots'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['portion_id'], ['stock_lot_portions.id'], name=op.f('fk_stock_lot_label_prints_portion_id_stock_lot_portions'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_stock_lot_label_prints'))
    )
    op.create_index(op.f('ix_stock_lot_label_prints_company_id'), 'stock_lot_label_prints', ['company_id'], unique=False)
    op.create_index(op.f('ix_stock_lot_label_prints_lot_id'), 'stock_lot_label_prints', ['lot_id'], unique=False)
    op.create_index('ix_stock_lot_label_prints_portion', 'stock_lot_label_prints', ['portion_id', 'printed_at'], unique=False)


def downgrade() -> None:
    op.drop_index('ix_stock_lot_label_prints_portion', table_name='stock_lot_label_prints')
    op.drop_index(op.f('ix_stock_lot_label_prints_lot_id'), table_name='stock_lot_label_prints')
    op.drop_index(op.f('ix_stock_lot_label_prints_company_id'), table_name='stock_lot_label_prints')
    op.drop_table('stock_lot_label_prints')
