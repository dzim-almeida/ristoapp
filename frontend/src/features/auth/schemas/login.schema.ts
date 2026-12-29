// Login form. Validates little on purpose: login only compares credentials.
// Creation rules (8-char minimum, strict e-mail) belong to the registration
// (Spec 05 §5); applying them here could lock out existing accounts.
import { z } from 'zod'

import { PASSWORD_MAX_LENGTH } from '../constants'

/** Something before and after an @; the backend decides the rest. */
const EMAIL_SHAPE = /^[^\s@]+@[^\s@]+$/

export const loginFormSchema = z.object({
  email: z
    .string()
    .trim()
    // abort: an empty e-mail shows only "Informe seu e-mail.", not the format error too
    .min(1, { message: 'Informe seu e-mail.', abort: true })
    .regex(EMAIL_SHAPE, 'Informe um e-mail válido.'),
  password: z
    .string()
    .min(1, 'Informe sua senha.')
    .max(PASSWORD_MAX_LENGTH, `A senha pode ter no máximo ${PASSWORD_MAX_LENGTH} caracteres.`),
  rememberMe: z.boolean(),
})

export type LoginFormValues = z.infer<typeof loginFormSchema>

export const loginFormDefaults: LoginFormValues = {
  email: '',
  password: '',
  rememberMe: false,
}

// --- E-mail and notice brought by history.state (Spec 12 §9.2, Spec 15 §7.3) -------------
// They travel in history.state, not in the URL (history, shared links, access logs).
// Each field is validated alone: an invalid notice does not drop the e-mail.

export const loginPrefillSchema = z.object({
  email: z.string().trim().max(255).regex(EMAIL_SHAPE).optional().catch(undefined),
  notice: z.string().trim().min(1).max(300).optional().catch(undefined),
  // Absent or unknown: the end-of-step look (Spec 15)
  noticeTone: z.enum(['neutral', 'success']).optional().catch(undefined),
})

export interface LoginPrefill {
  email: string | null
  /** Why the password step ended (expired step, temporary password expired...). */
  notice: string | null
  noticeTone: 'neutral' | 'success'
}

export function readLoginPrefill(state: unknown): LoginPrefill {
  const parsed = loginPrefillSchema.safeParse(state ?? {})
  return {
    email: parsed.success ? (parsed.data.email ?? null) : null,
    notice: parsed.success ? (parsed.data.notice ?? null) : null,
    noticeTone: parsed.success ? (parsed.data.noticeTone ?? 'neutral') : 'neutral',
  }
}
