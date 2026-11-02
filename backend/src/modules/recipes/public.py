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
    TheoreticalCost,
    get_production_recipes,
    get_recipe_ids_in_category,
    get_theoretical_costs,
)

__all__ = [
    # What a production order reads of a recipe (Tech-spec 09)
    "ProductionRecipe",
    "ProductionRecipeLine",
    "ProductionRecipeType",
    "TheoreticalCost",
    "get_production_recipes",
    "get_theoretical_costs",
    # The category filter of the order list
    "get_recipe_ids_in_category",
]
