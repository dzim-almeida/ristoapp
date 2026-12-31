"""Public contract of the recipes module.

Other modules import from here and nowhere else in `recipes`. Rules for this file:

- expose functions and types, never ORM models;
- functions exposed here never commit: the caller's use case owns the transaction;
- the recipes module never imports the production module (production decision 1).
"""

from src.modules.recipes.costing import DishCmv, Health, dish_cmv

# Cost, price and CMV % of the dishes, for the sales and the dashboard (Tech-spec 24)
from src.modules.recipes.services.dish_financials import DishFinancials, get_dish_financials

# The change of the unit of an item: registered in the inventory by main.py (Tech-spec 23)
from src.modules.recipes.services.item_replacement import recipe_replacement
# Stock count (Tech-spec 17)
from src.modules.recipes.services.item_use import ItemRecipeUse, get_item_recipe_use
from src.modules.recipes.services.production_recipes import (
    ProductionRecipe,
    ProductionRecipeLine,
    ProductionRecipeType,
    ProductionShelfLife,
    TheoreticalCost,
    get_production_recipes,
    get_recipe_ids_in_category,
    get_theoretical_costs,
)
from src.modules.recipes.services.shelf_lives import conservation_mode_usage

# Operational mode (Tech-spec 15): the recipe reads of the device, by TenantContext
from src.modules.recipes.schemas.categories import RecipeCategoryOptionOut
from src.modules.recipes.schemas.recipes import ListRecipesQuery, RecipeCookOut, RecipeListOut, RecipeOut
from src.modules.recipes.services.categories import list_category_options as list_recipe_category_options
from src.modules.recipes.services.listing import list_recipes
from src.modules.recipes.services.recipes import get_recipe_out

__all__ = [
    # What a production order reads of a recipe (Tech-spec 09)
    "ProductionRecipe",
    "ProductionRecipeLine",
    "ProductionRecipeType",
    "ProductionShelfLife",  # Tech-spec 10
    "TheoreticalCost",
    "get_production_recipes",
    "get_theoretical_costs",
    # The category filter of the order list
    "get_recipe_ids_in_category",
    # Direct use or only in sub-recipes, for the stock count report (Tech-spec 17)
    "ItemRecipeUse",
    "get_item_recipe_use",
    # Cost, price, CMV % and health band of the dishes (Tech-spec 24)
    "DishFinancials",
    "Health",
    "get_dish_financials",
    # The same percent and band for any cost and price (Tech-spec 39)
    "DishCmv",
    "dish_cmv",
    # How the recipes use a conservation mode, registered in the inventory by main.py (Tech-spec 10)
    "conservation_mode_usage",
    "recipe_replacement",
    # The recipe reads of the operational device (Tech-spec 15)
    "ListRecipesQuery",
    "RecipeCategoryOptionOut",
    "RecipeCookOut",  # what the cook and the device read (Tech-spec 18)
    "RecipeListOut",
    "RecipeOut",
    "get_recipe_out",
    "list_recipe_category_options",
    "list_recipes",
]
