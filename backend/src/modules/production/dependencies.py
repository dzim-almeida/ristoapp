from typing import Annotated

from fastapi import Depends

from src.modules.auth.public import CompanyRole, SecurityContext, require_roles

# Who opens, completes and cancels orders in the app (count decision 159): the cook only reads there
# and does those on the shared device, with the PIN. Reads and the preview stay open to every role.
ProductionWriterContext = Annotated[SecurityContext, Depends(require_roles(CompanyRole.ADMIN, CompanyRole.STOCKIST))]
