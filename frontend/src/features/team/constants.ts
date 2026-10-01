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
