import type { z } from 'zod'

import type {
  authCompanySchema,
  authResponseSchema,
  authUserSchema,
  changePasswordStepSchema,
  loginResponseSchema,
  roleSchema,
  sessionStepSchema,
} from './schemas/session.schema'
import type { endOthersResultSchema, myAccountSchema, mySessionSchema } from './schemas/account.schema'
import type { cnpjLookupResultSchema, cnpjLookupStatusSchema, companyAddressSchema } from './schemas/cnpj-lookup.schema'

export type Role = z.infer<typeof roleSchema>
export type AuthUser = z.infer<typeof authUserSchema>
export type AuthCompany = z.infer<typeof authCompanySchema>
export type AuthResponse = z.infer<typeof authResponseSchema>
/** Login (or password change) that opens a session: AuthResponse plus next_step. */
export type SessionStep = z.infer<typeof sessionStepSchema>
export type ChangePasswordStep = z.infer<typeof changePasswordStepSchema>
export type LoginResponse = z.infer<typeof loginResponseSchema>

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

export interface RegisterPayload {
  name: string
  email: string
  phone: string
  password: string
  corporate_name: string
  /** null: the app shows the corporate name (Auth 18 D3). */
  trade_name: string | null
  cnpj: string
  /** The address the CNPJ lookup found, or null (settings decision 41). */
  address: CompanyAddress | null
  accept_terms: true
}

export type CnpjLookupStatus = z.infer<typeof cnpjLookupStatusSchema>
export type CompanyAddress = z.infer<typeof companyAddressSchema>
export type CnpjLookupResult = z.infer<typeof cnpjLookupResultSchema>

// --- Minha Conta (Auth 23) ---------------------------------------------------------------
export type MyAccount = z.infer<typeof myAccountSchema>
export type MySession = z.infer<typeof mySessionSchema>
export type EndOthersResult = z.infer<typeof endOthersResultSchema>

/** The whole profile form: a null phone clears it (Auth 20). */
export interface UpdateMyProfilePayload {
  name: string
  phone: string | null
}

export interface ChangeMyPasswordPayload {
  current_password: string
  new_password: string
}

export type SessionStatus = 'unknown' | 'authenticated' | 'anonymous'

// --- TypeScript only (screen data) --------------------------------------------------
/** A statistic of the login brand panel ("+1.200 / Restaurantes ativos"). */
export interface BrandStat {
  value: string
  label: string
}
