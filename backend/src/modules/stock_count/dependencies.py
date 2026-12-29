"""Role dependencies of the stock count module (Stock-Count 01 §6.4 and Stock-Count 50 §6.2)."""

from typing import Annotated

from fastapi import Depends

from src.modules.auth.public import CompanyRole, SecurityContext, require_roles

# Who reads and works in the module (decision 13): admin and stockist
MEMBER_ROLES = (CompanyRole.ADMIN, CompanyRole.STOCKIST)
StockCountMemberContext = Annotated[SecurityContext, Depends(require_roles(*MEMBER_ROLES))]
member_dependency = Depends(require_roles(*MEMBER_ROLES))  # for APIRouter(dependencies=[...])

# The card routes also take the cook, limited to his own cards by services/access.py (remodeling decision 190)
CARD_ROLES = (*MEMBER_ROLES, CompanyRole.COOK)
StockCountCardContext = Annotated[SecurityContext, Depends(require_roles(*CARD_ROLES))]
card_dependency = Depends(require_roles(*CARD_ROLES))
