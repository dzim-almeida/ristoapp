import { LOGOUT_ROUTE_NAME } from '@/shared/layout/MainLayout/navigation'

import type { MemberRole, MemberStatus, TeamFilters } from './types'

export const TEAM_PAGE_SIZE = 20

/** Pause after the last key before the search reaches the URL (Team 04 §8.3). */
export const SEARCH_DEBOUNCE_MS = 300

/** How long the success notice stays (Team 04 §10.3). */
export const NOTICE_MS = 6000

/**
 * A role or status change reaches the member at the next refresh: up to
 * ACCESS_TOKEN_EXPIRE_MINUTES of production (team agreement, decisions 3 and 4).
 * Change it together with that setting.
 */
export const SESSION_CUTOFF_TEXT = 'em até 15 minutos'

export const teamKeys = {
  all: ['team'] as const,
  members: (filters: TeamFilters) => ['team', 'members', filters] as const,
  summary: ['team', 'summary'] as const,
  /** The e-mail stays in memory only; the logout clears the cache (Team 05 §8). */
  emailCheck: (email: string) => ['team', 'email-check', email] as const,
}

export const MEMBER_GONE_NOTICE = 'Este colaborador não está mais na equipe. A lista foi atualizada.'

/** Names of the roles and statuses on screen; icons and tones are in components/role-presentation.ts. */
export const ROLE_LABELS: Record<MemberRole, string> = {
  admin: 'Administrador',
  stockist: 'Estoquista',
  cook: 'Cozinheiro',
}

export const STATUS_LABELS: Record<MemberStatus, string> = {
  active: 'Ativo',
  pending: 'Aguardando primeiro acesso',
  inactive: 'Inativo',
}

// --- Registration and temporary password (Team 05) -----------------------------------

/** Pause after the last key before the e-mail is checked (Team 05 D4). */
export const EMAIL_CHECK_DEBOUNCE_MS = 400

/** A checked e-mail is not asked again for a while (typing it back and forth). */
export const EMAIL_CHECK_STALE_MS = 30_000

/** Mirror of TEMPORARY_PASSWORD_TTL_DAYS of the backend (Auth 13 §5): change both. */
export const TEMPORARY_PASSWORD_VALID_DAYS = 7

/** Fields of the form in screen order: the first with an error gets the focus. */
export const ADD_MEMBER_FIELD_ORDER = ['email', 'name', 'phone', 'role'] as const

/** A pending member whose password was lost on the way (network fell after the save). */
export const LOST_PASSWORD_HINT = 'Se você acabou de cadastrá-lo, gere uma nova senha provisória pela lista da equipe.'

/**
 * Routes that may leave a page with a temporary password on screen: the session
 * dropped or the role changed (Team 05 D6). The literal names belong to auth.
 */
export const PASSWORD_SAFE_EXITS: readonly string[] = ['login', LOGOUT_ROUTE_NAME, 'forbidden']

/** The e-mail check answers that block the submit, with the API messages (Team 02 §5). */
export const EMAIL_CHECK_ERRORS = {
  already_member: 'Este e-mail já faz parte da sua equipe.',
  email_in_use: 'Este e-mail já está em uso no RistoApp.',
} as const
