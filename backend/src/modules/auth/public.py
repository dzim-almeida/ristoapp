"""Public contract of the auth module.

Other modules import from here and nowhere else in `auth`, so its internals
(models, repository, service) can change freely. Rules for this file:

- expose functions and types, never ORM models;
- functions exposed here never commit: the caller's use case owns the transaction.
"""

from src.modules.auth.credentials import verify_user_password
from src.modules.auth.database.model import CompanyRole
from src.modules.auth.dependencies import (
    AdminContext,
    CurrentContext,
    SecurityContext,
    get_security_context,
    require_roles,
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
    get_email_status,
    get_member,
    list_members,
    lock_active_admins,
    reset_temporary_password,
    revoke_member_sessions,
    set_member_active,
    update_member_profile,
    update_member_role,
)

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
]
