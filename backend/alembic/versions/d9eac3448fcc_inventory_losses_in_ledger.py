"""inventory: losses in the ledger (Inventory 39; count decisions 149, 160 and 162)

A declared loss is linked to the waste line it wrote (movement_id, unique) and, for a loss of a lot,
to the lot (lot_id). The old rows keep both null: they were only an explanation. The downgrade
drops the two columns and their constraints.

Revision ID: d9eac3448fcc
Revises: 9e0dff833a45
Create Date: 2026-12-06 23:04:40.989787

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'd9eac3448fcc'
down_revision: Union[str, Sequence[str], None] = '9e0dff833a45'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column('stock_declared_losses', sa.Column('movement_id', sa.UUID(), nullable=True))
    op.add_column('stock_declared_losses', sa.Column('lot_id', sa.UUID(), nullable=True))
    op.create_unique_constraint(op.f('uq_stock_declared_losses_movement_id'), 'stock_declared_losses', ['movement_id'])
    op.create_foreign_key(op.f('fk_stock_declared_losses_movement_id_stock_movements'), 'stock_declared_losses', 'stock_movements', ['movement_id'], ['id'], ondelete='RESTRICT')
    op.create_foreign_key(op.f('fk_stock_declared_losses_lot_id_stock_lots'), 'stock_declared_losses', 'stock_lots', ['lot_id'], ['id'], ondelete='RESTRICT')


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_constraint(op.f('fk_stock_declared_losses_lot_id_stock_lots'), 'stock_declared_losses', type_='foreignkey')
    op.drop_constraint(op.f('fk_stock_declared_losses_movement_id_stock_movements'), 'stock_declared_losses', type_='foreignkey')
    op.drop_constraint(op.f('uq_stock_declared_losses_movement_id'), 'stock_declared_losses', type_='unique')
    op.drop_column('stock_declared_losses', 'lot_id')
    op.drop_column('stock_declared_losses', 'movement_id')
