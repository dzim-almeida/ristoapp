"""Name similarity for the recipe suggestion (Sales 03 §6.4; decision 26; D1).

The pg_trgm formula in Python, so the sales module neither needs a database extension nor
touches the recipes: alphanumeric words, each padded with two spaces before and one after,
the set of trigrams, shared ÷ (|A| + |B| − shared), over the inventory's normalized names.
"""

import re
from collections.abc import Sequence
from decimal import ROUND_HALF_UP, Decimal

from src.modules.inventory.public import normalize_name
from src.modules.recipes.public import RecipeListOut
from src.modules.sales.constants import SUGGESTION_REVIEW

_WORD = re.compile(r"[^\W_]+")
_PLACES = Decimal("0.001")


def trigrams(text: str) -> set[str]:
    found: set[str] = set()
    for word in _WORD.findall(normalize_name(text)):
        padded = f"  {word} "
        found.update(padded[index : index + 3] for index in range(len(padded) - 2))
    return found


def trigram_similarity(a: str, b: str) -> Decimal:
    """3 places, half up; 0 when both are empty."""
    first, second = trigrams(a), trigrams(b)
    shared = len(first & second)
    union = len(first) + len(second) - shared
    if union == 0:
        return Decimal("0.000")
    return (Decimal(shared) / Decimal(union)).quantize(_PLACES, rounding=ROUND_HALF_UP)


def suggest_recipe(name: str, recipes: Sequence[RecipeListOut]) -> tuple[RecipeListOut, Decimal] | None:
    """Best active final dish by similarity of the normalized names; ties break by the shorter
    code, then by id. None below SUGGESTION_REVIEW."""
    best: tuple[RecipeListOut, Decimal] | None = None
    for recipe in recipes:
        score = trigram_similarity(name, recipe.name)
        if best is None or score > best[1] or (score == best[1] and _tie_key(recipe) < _tie_key(best[0])):
            best = (recipe, score)
    if best is None or best[1] < SUGGESTION_REVIEW:
        return None
    return best


def _tie_key(recipe: RecipeListOut) -> tuple[int, str, str]:
    return (len(recipe.code), recipe.code, str(recipe.id))
