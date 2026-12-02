from typing import Annotated

from fastapi import Depends

from src.modules.auth.public import CompanyRole, SecurityContext, require_roles

# Admins and stockists receive notifications; the cook is out of the MVP (decision 38)
NotifiedContext = Annotated[
    SecurityContext, Depends(require_roles(CompanyRole.ADMIN, CompanyRole.STOCKIST))
]
