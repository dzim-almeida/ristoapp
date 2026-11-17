"""Minimal read contract of a tenant (CORE-02; operational decision 29)."""

import uuid
from typing import Protocol, runtime_checkable


@runtime_checkable
class TenantContext(Protocol):
    """What a read needs: the company and the role that filters what is shown.

    `role` is a plain `str` because the core never imports from modules/; the auth
    `CompanyRole` is a `str` enum, so `SecurityContext` satisfies this protocol unchanged.
    """

    @property
    def company_id(self) -> uuid.UUID: ...

    @property
    def role(self) -> str: ...
