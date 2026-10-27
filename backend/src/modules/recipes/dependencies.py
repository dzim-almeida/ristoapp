from typing import Annotated

from fastapi import Depends

from src.modules.auth.public import CompanyRole, SecurityContext, require_roles

# Who registers and edits recipes (tech-spec decision 31): the cook only reads
RecipeWriterContext = Annotated[
    SecurityContext, Depends(require_roles(CompanyRole.ADMIN, CompanyRole.STOCKIST))
]
