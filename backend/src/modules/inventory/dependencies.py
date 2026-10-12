from typing import Annotated

from fastapi import Depends

from src.modules.auth.public import CompanyRole, SecurityContext, require_roles

# Who registers and edits items and packages (decision 16). Role combinations live in the
# module that uses them.
InventoryWriterContext = Annotated[
    SecurityContext, Depends(require_roles(CompanyRole.ADMIN, CompanyRole.STOCKIST))
]
