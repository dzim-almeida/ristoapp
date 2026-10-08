"""Constants of the inventory module."""

CATEGORY_NAME_MAX_LENGTH = 80
CATEGORY_LIMIT_PER_COMPANY = 200  # bounds GET /categories/options (decision 18)

# Plan §2. Order kept in the response of POST /categories/suggested.
SUGGESTED_CATEGORIES = ("Laticínios", "Carnes", "Hortifrúti", "Secos", "Bebidas", "Descartáveis")
