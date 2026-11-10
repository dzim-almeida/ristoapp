"""Public contract of the recipes module.

Other modules import from here and nowhere else in `recipes`. Rules for this file:

- expose functions and types, never ORM models;
- functions exposed here never commit: the caller's use case owns the transaction;
- the recipes module never imports the production module (production decision 1).
"""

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
    # How the recipes use a conservation mode, registered in the inventory by main.py (Tech-spec 10)
    "conservation_mode_usage",
]
