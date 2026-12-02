"""Public contract of the auth module.

Other modules import from here and nowhere else in `auth`, so its internals
(models, repository, service) can change freely. Rules for this file:

- expose functions and types, never ORM models;
- functions exposed here never commit: the caller's use case owns the transaction.
"""

from src.modules.auth.company import (
    CompanyAddress,
    CompanyChanges,
    CompanyInfo,
    CompanyUpdate,
    get_company,
    update_company,
)
from src.modules.auth.credentials import verify_user_password
from src.modules.auth.database.model import CompanyRole
from src.modules.auth.dependencies import (
    AdminContext,
    CurrentContext,
    SecurityContext,
    get_security_context,
    require_roles,
    verify_origin,
)
from src.modules.auth.members import (
    EmailAlreadyInUseError,
    EmailStatus,
    IssuedTemporaryPassword,
    MemberAlreadyVerifiedError,
    MemberContractError,
    MemberFilters,
    MemberInfo,
    MemberStatusFilter,
    count_active_members_by_role,
    create_member_user,
    delete_pending_member,
    get_active_member_by_user,
    get_email_status,
    get_member,
    list_active_user_ids,
    list_members,
    lock_active_admins,
    reset_temporary_password,
    revoke_member_sessions,
    set_member_active,
    update_member_profile,
    update_member_role,
)
from src.modules.auth.schema import CompanyAddressIn
from src.modules.auth.security.password import hash_password, verify_password

__all__ = [
    # Security (Spec 08)
    "AdminContext",
    "CompanyRole",
    "CurrentContext",
    "SecurityContext",
    "get_security_context",
    "require_roles",
    # Members, for the team module (Spec 13)
    "EmailAlreadyInUseError",
    "EmailStatus",
    "IssuedTemporaryPassword",
    "MemberAlreadyVerifiedError",
    "MemberContractError",
    "MemberFilters",
    "MemberInfo",
    "MemberStatusFilter",
    "count_active_members_by_role",
    "create_member_user",
    "delete_pending_member",
    "get_email_status",
    "get_member",
    "list_members",
    "lock_active_admins",
    "reset_temporary_password",
    "revoke_member_sessions",
    "set_member_active",
    "update_member_profile",
    "update_member_role",
    # Reauthentication (Auth 16)
    "verify_user_password",
    # Operational mode (Auth 17): origin check of the device cookie routes, the PIN hash
    # (same algorithm as the password, operational decision 16) and the member able to operate
    "get_active_member_by_user",
    "hash_password",
    "verify_origin",
    "verify_password",
    # Company profile (Auth 18): read and edit the company, for the settings module
    "CompanyAddress",
    "CompanyAddressIn",
    "CompanyChanges",
    "CompanyInfo",
    "CompanyUpdate",
    "get_company",
    "update_company",
    # Notification recipients (Settings 03)
    "list_active_user_ids",
]
