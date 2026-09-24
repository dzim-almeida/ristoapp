"""Public contract of the auth module.

Other modules import from here and nowhere else in `auth`, so its internals
(models, repository, service) can change freely. Rules for this file:

- expose functions and types, never ORM models;
- functions exposed here never commit: the caller's use case owns the transaction.
"""

from src.modules.auth.database.model import CompanyRole
from src.modules.auth.dependencies import (
    AdminContext,
    CurrentContext,
    SecurityContext,
    get_security_context,
    require_roles,
)

__all__ = [
    "AdminContext",
    "CompanyRole",
    "CurrentContext",
    "SecurityContext",
    "get_security_context",
    "require_roles",
]
