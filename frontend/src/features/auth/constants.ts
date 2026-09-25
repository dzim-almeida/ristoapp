import type { BrandStat } from './types'

/** Same limit as the backend (Spec 03 §5.1). */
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
