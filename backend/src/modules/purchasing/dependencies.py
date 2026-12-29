from typing import Annotated

from fastapi import Depends

from src.modules.auth.public import CompanyRole, SecurityContext, require_roles

# Who uses Compras (decision 3): admin and stockist; the cook gets 403 FORBIDDEN_ROLE.
# Routes only the admin may use take `AdminContext` from the auth contract.
PurchasingContext = Annotated[SecurityContext, Depends(require_roles(CompanyRole.ADMIN, CompanyRole.STOCKIST))]
