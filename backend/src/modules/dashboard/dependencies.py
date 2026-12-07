"""Role dependency of the dashboard: admin only (dashboard decision 29; Dashboard 01 D1)."""

from typing import Annotated

from fastapi import Depends

from src.modules.auth.public import CompanyRole, SecurityContext, require_roles

AdminContext = Annotated[SecurityContext, Depends(require_roles(CompanyRole.ADMIN))]
admin_dependency = Depends(require_roles(CompanyRole.ADMIN))  # for APIRouter(dependencies=[...])
