import type { z } from 'zod'

import type { resetDoneSchema, resetRequestedSchema, resetStepSchema } from './schemas/password-reset.schema'
import type {
  authCompanySchema,
  authResponseSchema,
  authUserSchema,
  changePasswordStepSchema,
  loginResponseSchema,
  roleSchema,
  sessionStepSchema,
} from './schemas/session.schema'

export type Role = z.infer<typeof roleSchema>
export type AuthUser = z.infer<typeof authUserSchema>
export type AuthCompany = z.infer<typeof authCompanySchema>
export type AuthResponse = z.infer<typeof authResponseSchema>
/** Login (or password change) that opens a session: AuthResponse plus next_step. */
export type SessionStep = z.infer<typeof sessionStepSchema>
export type ChangePasswordStep = z.infer<typeof changePasswordStepSchema>
export type LoginResponse = z.infer<typeof loginResponseSchema>
export type ResetRequested = z.infer<typeof resetRequestedSchema>
export type ResetStep = z.infer<typeof resetStepSchema>
export type ResetDone = z.infer<typeof resetDoneSchema>

export interface LoginPayload {
  email: string
  password: string
  remember_me: boolean
}

export interface ChangePasswordPayload {
  challenge_token: string
  new_password: string
  accept_terms: true
}

export interface ChangeOwnPasswordPayload {
  current_password: string
  new_password: string
}

export interface RegisterPayload {
  name: string
  email: string
  phone: string
  password: string
  trade_name: string
  cnpj: string
  accept_terms: true
}

export type SessionStatus = 'unknown' | 'authenticated' | 'anonymous'

// --- TypeScript only (screen data) --------------------------------------------------
/** A statistic of the login brand panel ("+1.200 / Restaurantes ativos"). */
export interface BrandStat {
  value: string
  label: string
}

export interface VerifyResetCodePayload {
  email: string
  code: string
}

export interface ConfirmPasswordResetPayload {
  challenge_token: string
  new_password: string
}
