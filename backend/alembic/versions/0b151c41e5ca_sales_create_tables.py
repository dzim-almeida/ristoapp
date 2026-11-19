"""sales: create tables (Sales 01; sales decisions 5, 7, 17, 19, 20, 25 and 32)

Postings, their products and lines per item, shortfall resolutions, product links, column
profiles and the VD counter. The downgrade refuses to erase sales history.

Revision ID: 0b151c41e5ca
Revises: 2189bbaa3a5c
Create Date: 2026-11-19 12:25:08.166445

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '0b151c41e5ca'
down_revision: Union[str, Sequence[str], None] = '2189bbaa3a5c'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table('sale_column_profiles',
    sa.Column('code_column', sa.String(length=80), nullable=False),
    sa.Column('name_column', sa.String(length=80), nullable=False),
    sa.Column('quantity_column', sa.String(length=80), nullable=False),
    sa.Column('price_column', sa.String(length=80), nullable=True),
    sa.Column('total_column', sa.String(length=80), nullable=True),
    sa.Column('id', sa.UUID(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('company_id', sa.UUID(), nullable=False),
    sa.Column('created_by', sa.UUID(), nullable=False),
    sa.ForeignKeyConstraint(['company_id'], ['companies.id'], name=op.f('fk_sale_column_profiles_company_id_companies'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['created_by'], ['users.id'], name=op.f('fk_sale_column_profiles_created_by_users'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_sale_column_profiles')),
    sa.UniqueConstraint('company_id', name='uq_sale_column_profiles_company')
    )
    op.create_index(op.f('ix_sale_column_profiles_company_id'), 'sale_column_profiles', ['company_id'], unique=False)
    op.create_table('sale_posting_counters',
    sa.Column('company_id', sa.UUID(), nullable=False),
    sa.Column('year', sa.Integer(), nullable=False),
    sa.Column('last_number', sa.Integer(), nullable=False),
    sa.ForeignKeyConstraint(['company_id'], ['companies.id'], name=op.f('fk_sale_posting_counters_company_id_companies'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('company_id', 'year', name=op.f('pk_sale_posting_counters'))
    )
    op.create_table('sale_postings',
    sa.Column('code_year', sa.Integer(), nullable=False),
    sa.Column('code_number', sa.Integer(), nullable=False),
    sa.Column('status', sa.String(length=10), server_default=sa.text("'confirmed'"), nullable=False),
    sa.Column('source', sa.String(length=10), nullable=False),
    sa.Column('period_start', sa.Date(), nullable=False),
    sa.Column('period_end', sa.Date(), nullable=False),
    sa.Column('file_name', sa.String(length=200), nullable=True),
    sa.Column('file_size', sa.Integer(), nullable=True),
    sa.Column('file_hash', sa.String(length=64), nullable=True),
    sa.Column('uploaded_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('confirmed_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('created_by_name', sa.String(length=150), nullable=False),
    sa.Column('total_revenue', sa.Numeric(precision=14, scale=2), nullable=True),
    sa.Column('covered_revenue', sa.Numeric(precision=14, scale=2), nullable=True),
    sa.Column('total_units', sa.Numeric(precision=14, scale=3), nullable=False),
    sa.Column('covered_units', sa.Numeric(precision=14, scale=3), nullable=False),
    sa.Column('consumption_value', sa.Numeric(precision=14, scale=2), server_default=sa.text('0'), nullable=False),
    sa.Column('reversed_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('reversed_by', sa.UUID(), nullable=True),
    sa.Column('reversed_by_name', sa.String(length=150), nullable=True),
    sa.Column('reversal_reason', sa.String(length=400), nullable=True),
    sa.Column('id', sa.UUID(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('company_id', sa.UUID(), nullable=False),
    sa.Column('created_by', sa.UUID(), nullable=False),
    sa.CheckConstraint("(source = 'file' AND file_hash IS NOT NULL AND file_name IS NOT NULL AND file_size > 0 AND uploaded_at IS NOT NULL) OR (source = 'manual' AND file_hash IS NULL AND file_name IS NULL AND file_size IS NULL AND uploaded_at IS NULL)", name=op.f('ck_sale_postings_source_columns_consistent')),
    sa.CheckConstraint("(status = 'confirmed' AND reversed_at IS NULL AND reversed_by IS NULL AND reversal_reason IS NULL) OR (status = 'reversed' AND reversed_at IS NOT NULL AND reversed_by IS NOT NULL AND reversal_reason IS NOT NULL)", name=op.f('ck_sale_postings_status_columns_consistent')),
    sa.CheckConstraint("file_hash IS NULL OR file_hash ~ '^[0-9a-f]{64}$'", name=op.f('ck_sale_postings_file_hash_format')),
    sa.CheckConstraint("source IN ('file', 'manual')", name=op.f('ck_sale_postings_source_valid')),
    sa.CheckConstraint("status IN ('confirmed', 'reversed')", name=op.f('ck_sale_postings_status_valid')),
    sa.CheckConstraint('covered_units >= 0 AND covered_units <= total_units AND ((total_revenue IS NULL AND covered_revenue IS NULL) OR (total_revenue IS NOT NULL AND covered_revenue IS NOT NULL AND covered_revenue >= 0 AND covered_revenue <= total_revenue))', name=op.f('ck_sale_postings_coverage_valid')),
    sa.CheckConstraint('period_start <= period_end', name=op.f('ck_sale_postings_period_ordered')),
    sa.ForeignKeyConstraint(['company_id'], ['companies.id'], name=op.f('fk_sale_postings_company_id_companies'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['created_by'], ['users.id'], name=op.f('fk_sale_postings_created_by_users'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['reversed_by'], ['users.id'], name=op.f('fk_sale_postings_reversed_by_users'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_sale_postings')),
    sa.UniqueConstraint('company_id', 'code_year', 'code_number', name='uq_sale_postings_company_code')
    )
    op.create_index('ix_sale_postings_company_confirmed', 'sale_postings', ['company_id', sa.literal_column('confirmed_at DESC')], unique=False)
    op.create_index('ix_sale_postings_company_hash', 'sale_postings', ['company_id', 'file_hash'], unique=False, postgresql_where=sa.text('file_hash IS NOT NULL'))
    op.create_index(op.f('ix_sale_postings_company_id'), 'sale_postings', ['company_id'], unique=False)
    op.create_table('sale_posting_lines',
    sa.Column('posting_id', sa.UUID(), nullable=False),
    sa.Column('item_id', sa.UUID(), nullable=False),
    sa.Column('item_name', sa.String(length=120), nullable=False),
    sa.Column('requested', sa.Numeric(precision=20, scale=4), nullable=False),
    sa.Column('posted', sa.Numeric(precision=20, scale=4), nullable=False),
    sa.Column('shortfall', sa.Numeric(precision=20, scale=4), nullable=False),
    sa.Column('resolved_quantity', sa.Numeric(precision=20, scale=4), server_default=sa.text('0'), nullable=False),
    sa.Column('balance_after', sa.Numeric(precision=20, scale=4), nullable=False),
    sa.Column('shortfall_reason', sa.String(length=20), nullable=True),
    sa.Column('total_value', sa.Numeric(precision=14, scale=2), nullable=False),
    sa.Column('cancelled_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('id', sa.UUID(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('company_id', sa.UUID(), nullable=False),
    sa.CheckConstraint("shortfall_reason IS NULL OR shortfall_reason IN ('NO_STOCK', 'ONLY_EXPIRED')", name=op.f('ck_sale_posting_lines_shortfall_reason_valid')),
    sa.CheckConstraint('(shortfall = 0) = (shortfall_reason IS NULL)', name=op.f('ck_sale_posting_lines_shortfall_with_reason')),
    sa.CheckConstraint('balance_after >= 0', name=op.f('ck_sale_posting_lines_balance_after_not_negative')),
    sa.CheckConstraint('posted >= 0', name=op.f('ck_sale_posting_lines_posted_not_negative')),
    sa.CheckConstraint('requested > 0', name=op.f('ck_sale_posting_lines_requested_positive')),
    sa.CheckConstraint('resolved_quantity >= 0 AND resolved_quantity <= shortfall', name=op.f('ck_sale_posting_lines_resolved_within_shortfall')),
    sa.CheckConstraint('shortfall = requested - posted', name=op.f('ck_sale_posting_lines_shortfall_is_the_rest')),
    sa.ForeignKeyConstraint(['company_id'], ['companies.id'], name=op.f('fk_sale_posting_lines_company_id_companies'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['item_id'], ['inventory_items.id'], name=op.f('fk_sale_posting_lines_item_id_inventory_items'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['posting_id'], ['sale_postings.id'], name=op.f('fk_sale_posting_lines_posting_id_sale_postings'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_sale_posting_lines')),
    sa.UniqueConstraint('posting_id', 'item_id', name='uq_sale_posting_lines_posting_item')
    )
    op.create_index(op.f('ix_sale_posting_lines_company_id'), 'sale_posting_lines', ['company_id'], unique=False)
    op.create_index(op.f('ix_sale_posting_lines_posting_id'), 'sale_posting_lines', ['posting_id'], unique=False)
    op.create_table('sale_posting_products',
    sa.Column('posting_id', sa.UUID(), nullable=False),
    sa.Column('position', sa.Integer(), nullable=False),
    sa.Column('product_code', sa.String(length=40), nullable=True),
    sa.Column('product_key', sa.String(length=40), nullable=True),
    sa.Column('product_name', sa.String(length=200), nullable=False),
    sa.Column('quantity', sa.Numeric(precision=14, scale=3), nullable=False),
    sa.Column('unit_price', sa.Numeric(precision=14, scale=2), nullable=True),
    sa.Column('revenue', sa.Numeric(precision=14, scale=2), nullable=True),
    sa.Column('target_kind', sa.String(length=20), nullable=False),
    sa.Column('recipe_id', sa.UUID(), nullable=True),
    sa.Column('item_id', sa.UUID(), nullable=True),
    sa.Column('recipe_code', sa.String(length=20), nullable=True),
    sa.Column('recipe_name', sa.String(length=120), nullable=True),
    sa.Column('id', sa.UUID(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('company_id', sa.UUID(), nullable=False),
    sa.CheckConstraint("(target_kind = 'recipe' AND recipe_id IS NOT NULL AND item_id IS NULL) OR (target_kind = 'resale_item' AND item_id IS NOT NULL AND recipe_id IS NULL) OR (target_kind = 'ignore' AND recipe_id IS NULL AND item_id IS NULL)", name=op.f('ck_sale_posting_products_target_consistent')),
    sa.CheckConstraint("target_kind IN ('recipe', 'resale_item', 'ignore')", name=op.f('ck_sale_posting_products_target_kind_valid')),
    sa.CheckConstraint('(product_code IS NULL) = (product_key IS NULL)', name=op.f('ck_sale_posting_products_product_key_with_code')),
    sa.CheckConstraint('quantity > 0', name=op.f('ck_sale_posting_products_quantity_positive')),
    sa.ForeignKeyConstraint(['company_id'], ['companies.id'], name=op.f('fk_sale_posting_products_company_id_companies'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['item_id'], ['inventory_items.id'], name=op.f('fk_sale_posting_products_item_id_inventory_items'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['posting_id'], ['sale_postings.id'], name=op.f('fk_sale_posting_products_posting_id_sale_postings'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['recipe_id'], ['recipes.id'], name=op.f('fk_sale_posting_products_recipe_id_recipes'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_sale_posting_products')),
    sa.UniqueConstraint('posting_id', 'position', name='uq_sale_posting_products_posting_position')
    )
    op.create_index(op.f('ix_sale_posting_products_company_id'), 'sale_posting_products', ['company_id'], unique=False)
    op.create_index(op.f('ix_sale_posting_products_posting_id'), 'sale_posting_products', ['posting_id'], unique=False)
    op.create_table('sale_product_links',
    sa.Column('product_key', sa.String(length=40), nullable=False),
    sa.Column('product_code', sa.String(length=40), nullable=False),
    sa.Column('product_name', sa.String(length=200), nullable=False),
    sa.Column('target_kind', sa.String(length=20), nullable=False),
    sa.Column('recipe_id', sa.UUID(), nullable=True),
    sa.Column('item_id', sa.UUID(), nullable=True),
    sa.Column('id', sa.UUID(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('company_id', sa.UUID(), nullable=False),
    sa.Column('created_by', sa.UUID(), nullable=False),
    sa.CheckConstraint("(target_kind = 'recipe' AND recipe_id IS NOT NULL AND item_id IS NULL) OR (target_kind = 'resale_item' AND item_id IS NOT NULL AND recipe_id IS NULL) OR (target_kind = 'ignore' AND recipe_id IS NULL AND item_id IS NULL)", name=op.f('ck_sale_product_links_target_consistent')),
    sa.CheckConstraint("target_kind IN ('recipe', 'resale_item', 'ignore')", name=op.f('ck_sale_product_links_target_kind_valid')),
    sa.ForeignKeyConstraint(['company_id'], ['companies.id'], name=op.f('fk_sale_product_links_company_id_companies'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['created_by'], ['users.id'], name=op.f('fk_sale_product_links_created_by_users'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['item_id'], ['inventory_items.id'], name=op.f('fk_sale_product_links_item_id_inventory_items'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['recipe_id'], ['recipes.id'], name=op.f('fk_sale_product_links_recipe_id_recipes'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_sale_product_links')),
    sa.UniqueConstraint('company_id', 'product_key', name='uq_sale_product_links_company_key')
    )
    op.create_index(op.f('ix_sale_product_links_company_id'), 'sale_product_links', ['company_id'], unique=False)
    op.create_index(op.f('ix_sale_product_links_item_id'), 'sale_product_links', ['item_id'], unique=False)
    op.create_index(op.f('ix_sale_product_links_recipe_id'), 'sale_product_links', ['recipe_id'], unique=False)
    op.create_table('sale_shortfall_resolutions',
    sa.Column('posting_line_id', sa.UUID(), nullable=False),
    sa.Column('quantity', sa.Numeric(precision=20, scale=4), nullable=False),
    sa.Column('total_value', sa.Numeric(precision=14, scale=2), nullable=False),
    sa.Column('resolved_by_name', sa.String(length=150), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('id', sa.UUID(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('company_id', sa.UUID(), nullable=False),
    sa.Column('created_by', sa.UUID(), nullable=False),
    sa.CheckConstraint('quantity > 0', name=op.f('ck_sale_shortfall_resolutions_quantity_positive')),
    sa.ForeignKeyConstraint(['company_id'], ['companies.id'], name=op.f('fk_sale_shortfall_resolutions_company_id_companies'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['created_by'], ['users.id'], name=op.f('fk_sale_shortfall_resolutions_created_by_users'), ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['posting_line_id'], ['sale_posting_lines.id'], name=op.f('fk_sale_shortfall_resolutions_posting_line_id_sale_posting_lines'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_sale_shortfall_resolutions'))
    )
    op.create_index(op.f('ix_sale_shortfall_resolutions_company_id'), 'sale_shortfall_resolutions', ['company_id'], unique=False)
    op.create_index(op.f('ix_sale_shortfall_resolutions_posting_line_id'), 'sale_shortfall_resolutions', ['posting_line_id'], unique=False)


def downgrade() -> None:
    """Downgrade schema."""
    op.execute(
        """
        DO $$
        BEGIN
            IF EXISTS (SELECT 1 FROM sale_postings) THEN
                RAISE EXCEPTION 'sale_postings has rows: the downgrade would erase sales history';
            END IF;
        END
        $$;
        """
    )
    op.drop_index(op.f('ix_sale_shortfall_resolutions_posting_line_id'), table_name='sale_shortfall_resolutions')
    op.drop_index(op.f('ix_sale_shortfall_resolutions_company_id'), table_name='sale_shortfall_resolutions')
    op.drop_table('sale_shortfall_resolutions')
    op.drop_index(op.f('ix_sale_product_links_recipe_id'), table_name='sale_product_links')
    op.drop_index(op.f('ix_sale_product_links_item_id'), table_name='sale_product_links')
    op.drop_index(op.f('ix_sale_product_links_company_id'), table_name='sale_product_links')
    op.drop_table('sale_product_links')
    op.drop_index(op.f('ix_sale_posting_products_posting_id'), table_name='sale_posting_products')
    op.drop_index(op.f('ix_sale_posting_products_company_id'), table_name='sale_posting_products')
    op.drop_table('sale_posting_products')
    op.drop_index(op.f('ix_sale_posting_lines_posting_id'), table_name='sale_posting_lines')
    op.drop_index(op.f('ix_sale_posting_lines_company_id'), table_name='sale_posting_lines')
    op.drop_table('sale_posting_lines')
    op.drop_index(op.f('ix_sale_postings_company_id'), table_name='sale_postings')
    op.drop_index('ix_sale_postings_company_hash', table_name='sale_postings', postgresql_where=sa.text('file_hash IS NOT NULL'))
    op.drop_index('ix_sale_postings_company_confirmed', table_name='sale_postings')
    op.drop_table('sale_postings')
    op.drop_table('sale_posting_counters')
    op.drop_index(op.f('ix_sale_column_profiles_company_id'), table_name='sale_column_profiles')
    op.drop_table('sale_column_profiles')
