"""Public contract of the production module.

Nothing is exposed: no other module uses production (production decision 1). Rules for this
file: expose functions and types, never ORM models; functions exposed here never commit.
"""

__all__: list[str] = []
