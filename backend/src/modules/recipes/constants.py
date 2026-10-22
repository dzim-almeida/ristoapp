"""Limits and fixed values of the recipes module."""

CATEGORY_NAME_MAX_LENGTH = 80
CATEGORY_LIMIT_PER_COMPANY = 200  # bounds GET /categories/options (as Inventory 01)

# Tech-spec decision 25. Order kept in the response of POST /categories/suggested.
SUGGESTED_CATEGORIES = (
    "Entradas",
    "Pratos Principais",
    "Massas",
    "Sobremesas",
    "Bebidas",
    "Bases, Molhos & Caldos",
)
