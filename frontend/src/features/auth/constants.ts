import type { BrandStat } from './types'

/** Same limits as the backend (Spec 03 §5.1). */
export const PASSWORD_MIN_LENGTH = 8
export const PASSWORD_MAX_LENGTH = 128

/** Support channel. Without it, the support links are hidden (a broken link is worse). */
export const SUPPORT_URL: string | null = import.meta.env.VITE_SUPPORT_URL || null

/**
 * "Esqueci minha senha": password recovery is post-MVP, so it leads to support,
 * ideally with a ready message (e.g. https://wa.me/55...?text=...). Falls back to
 * the generic support channel.
 */
export const PASSWORD_HELP_URL: string | null =
  import.meta.env.VITE_PASSWORD_HELP_URL || SUPPORT_URL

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

/** Wait after the last keystroke before looking up the CNPJ (Auth 22 §6.2). */
export const CNPJ_LOOKUP_DEBOUNCE_MS = 400

/** Order of the fields on screen, to focus the first one with an error. */
export const REGISTER_FIELD_ORDER = [
  'name',
  'email',
  'phone',
  'password',
  'cnpj',
  'corporateName',
  'tradeName',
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

// --- Minha Conta (Auth 23) -----------------------------------------------------------------

/** Routes of Minha Conta that other pages link to (Settings 04: the account summary). */
export const MY_PROFILE_ROUTE_NAME = 'meu-perfil'
export const PASSWORD_SECURITY_ROUTE_NAME = 'senha-seguranca'

/** Query keys of Minha Conta: the own profile and the sessions. */
export const accountKeys = {
  all: ['account'] as const,
  me: () => [...accountKeys.all, 'me'] as const,
  sessions: () => [...accountKeys.all, 'sessions'] as const,
}

/** How long a success notice stays (as in the team, Team 04). */
export const ACCOUNT_NOTICE_MS = 6000

/** The role of the account, in Portuguese (Vínculo com o restaurante). */
export const ROLE_LABELS = { admin: 'Administrador', stockist: 'Estoquista', cook: 'Cozinheiro' } as const
