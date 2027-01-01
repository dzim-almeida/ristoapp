import type { BrandStat, Role } from './types'

/** Same limits as the backend (Spec 03 §5.1). */
export const PASSWORD_MIN_LENGTH = 8
export const PASSWORD_MAX_LENGTH = 128

/** "Minha conta › Alterar senha" (Auth 20). Portuguese, like the other signed-in routes. */
export const ACCOUNT_PASSWORD_ROUTE_NAME = 'minha-senha'

/** Admin only; it was everyone's first screen until NAV-03. */
export const DASHBOARD_ROUTE_NAME = 'painel'
/** Its first page, where "/painel" lands; the lists inside it have their own addresses (Dashboard 15 §4). */
export const DASHBOARD_OVERVIEW_ROUTE_NAME = 'painel-visao-geral'

/** Where each role starts: the route names of the modules (NAV-03 §3). */
export const HOME_BY_ROLE: Record<Role, string> = {
  admin: DASHBOARD_ROUTE_NAME,
  stockist: 'estoque',
  cook: 'producao',
}

/** Support channel. Without it, the support links are hidden (a broken link is worse). */
export const SUPPORT_URL: string | null = import.meta.env.VITE_SUPPORT_URL || null

/**
 * Login panel statistics. Only confirmed numbers: invented figures on a login page
 * are misleading advertising (Spec 10 §7). Empty until the business confirms them.
 */
export const LOGIN_STATS: BrandStat[] = []

// --- Login panel copy (transcribed from the Figma, approved by the user) -------------
export const LOGIN_PANEL_BADGE = 'Alto padrão de mercado'
export const LOGIN_PANEL_QUOTE =
  '“Gestão operacional e controle de estoque de alto desempenho para a gastronomia profissional.”'
export const LOGIN_PANEL_TEXT =
  'Projetado exclusivamente para salões, cozinhas de precisão e operações gastronômicas que não admitem interrupções.'

// --- Registration ---------------------------------------------------------------------

/** Order of the fields on screen, to focus the first one with an error. */
export const REGISTER_FIELD_ORDER = [
  'name',
  'email',
  'phone',
  'password',
  'tradeName',
  'cnpj',
  'acceptTerms',
] as const

/** The phone mask lives in shared/ since the team feature uses it too (Team 04 §8.4). */
export { PHONE_MASK } from '@/shared/utils/phone'

/**
 * Alphanumeric CNPJ: the first 12 positions take letters and digits (uppercased),
 * the 2 check digits only digits.
 */
export const CNPJ_MASK = {
  mask: 'SS.SSS.SSS/SSSS-##',
  tokens: {
    S: { pattern: /[0-9A-Za-z]/, transform: (char: string) => char.toUpperCase() },
  },
}

/**
 * Terms of Use and Privacy Policy. Required in production (the build fails without
 * them, see vite.config.ts): an acceptance is only valid if the user can read it.
 */
export const TERMS_URL: string | null = import.meta.env.VITE_TERMS_URL || null
export const PRIVACY_URL: string | null = import.meta.env.VITE_PRIVACY_URL || null

// --- Password step of the first access (Spec 15 §6, §8.4) ---------------------------------

/** The step counts as over this long before the backend's end, so the request still arrives. */
export const CHALLENGE_SAFETY_MARGIN_MS = 5_000
/** "Expires in less than a minute" notice. */
export const CHALLENGE_WARNING_MS = 60_000
/** Same text as the backend's STEP_TOKEN_INVALID (Spec 14 §4.2). */
export const STEP_EXPIRED_MESSAGE = 'Sua etapa de acesso expirou. Entre novamente.'

// --- Password recovery (Auth 21) ----------------------------------------------------------

/** Same length as the backend (Auth 19, PASSWORD_RESET_CODE_LENGTH). */
export const RESET_CODE_LENGTH = 6
/** "Reenviar código" stays disabled this long after each send (L7). */
export const RESET_RESEND_COOLDOWN_MS = 60_000
/** Same text as the backend's STEP_TOKEN_INVALID on /password-reset/confirm (Auth 19 §4.3). */
export const RESET_STEP_EXPIRED_MESSAGE = 'O prazo para criar a nova senha terminou. Peça um novo código.'
/** Login notice after a successful recovery (agreement, "Telas e estados"). */
export const RESET_DONE_NOTICE = 'Senha redefinida. Entre com a nova senha.'
