"""Allow imported dishes without pricing data."""

from alembic import op

revision = "8bfda1cb3649"
down_revision = "e41b9ac7026d"
branch_labels = None
depends_on = None

NAME = "ck_recipes_type_fields_consistent"
BASE = (
    "(recipe_type = 'final_dish' AND inventory_item_id IS NULL AND losses_cost IS NULL"
    " AND additional_costs IS NOT NULL AND other_fees IS NOT NULL"
)
SUB_RECIPE = (
    " OR (recipe_type = 'sub_recipe' AND inventory_item_id IS NOT NULL AND losses_cost IS NOT NULL"
    " AND serving_container IS NULL AND additional_costs IS NULL AND other_fees IS NULL"
    " AND markup IS NULL AND menu_price IS NULL)"
)


def _replace(price_condition: str) -> None:
    op.drop_constraint(op.f(NAME), "recipes", type_="check")
    op.create_check_constraint(op.f(NAME), "recipes", BASE + price_condition + ")" + SUB_RECIPE)


def upgrade() -> None:
    _replace("")


def downgrade() -> None:
    _replace(" AND markup IS NOT NULL AND menu_price IS NOT NULL")
