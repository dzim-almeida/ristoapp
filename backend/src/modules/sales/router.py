"""Routes of the sales module, admin only (sales decision 2; Sales 01 D6).

The admin dependency sits on the router, so every route added here is the admin's. The sales
status read, open to the stockist too, gets its own router (Sales 09)."""

from fastapi import APIRouter, Depends

from src.modules.auth.public import CompanyRole, require_roles

router = APIRouter(
    prefix="/api/v1/sales", tags=["sales"], dependencies=[Depends(require_roles(CompanyRole.ADMIN))]
)
