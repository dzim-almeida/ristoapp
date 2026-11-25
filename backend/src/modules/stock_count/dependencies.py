"""Role dependencies of the stock count module (Stock-Count 01 §6.4)."""

from typing import Annotated

from fastapi import Depends

from src.modules.auth.public import CompanyRole, SecurityContext, require_roles

# Who reads and works in the stock count module: the cook stays out of V1 (decision 13).
MEMBER_ROLES = (CompanyRole.ADMIN, CompanyRole.STOCKIST)
StockCountMemberContext = Annotated[SecurityContext, Depends(require_roles(*MEMBER_ROLES))]
member_dependency = Depends(require_roles(*MEMBER_ROLES))  # for APIRouter(dependencies=[...])
