import { http } from '@/shared/api/client'
import { successEnvelope } from '@/shared/api/envelope'

import { cnpjLookupResultSchema } from './schemas/cnpj-lookup.schema'
import { authResponseSchema, loginResponseSchema, sessionStepSchema } from './schemas/session.schema'
import type {
  AuthResponse,
  ChangePasswordPayload,
  CnpjLookupResult,
  LoginPayload,
  LoginResponse,
  RegisterPayload,
  SessionStep,
} from './types'

// A 401 from an auth route means wrong credentials, a dead session or an expired
// password step, never an expired access token: the interceptor must not try a refresh.
const AUTH = { skipAuthRefresh: true } as const

const authEnvelope = successEnvelope(authResponseSchema)
const loginEnvelope = successEnvelope(loginResponseSchema)
const sessionStepEnvelope = successEnvelope(sessionStepSchema)
const cnpjLookupEnvelope = successEnvelope(cnpjLookupResultSchema)

// `unknown` until parsed: the only way to get an AuthResponse is through the schema.
function parseAuth(body: unknown): AuthResponse {
  return authEnvelope.parse(body).data
}

export const authService = {
  /** A session, or the password step of a temporary password (Spec 14 §4.1). */
  async login(payload: LoginPayload): Promise<LoginResponse> {
    const { data } = await http.post<unknown>('/auth/login', payload, AUTH)
    return loginEnvelope.parse(data).data
  },

  /** End of the password step. The step token goes in the body, never as a Bearer (Spec 14 §4.2). */
  async changePassword(payload: ChangePasswordPayload): Promise<SessionStep> {
    const { data } = await http.post<unknown>('/auth/change-password', payload, AUTH)
    return sessionStepEnvelope.parse(data).data
  },

  async register(payload: RegisterPayload): Promise<AuthResponse> {
    const { data } = await http.post<unknown>('/auth/register', payload, AUTH)
    return parseAuth(data)
  },

  /** Company data of a CNPJ, before the sign-up; always a status, never an error of its own (Auth 19). */
  async lookupCnpj(cnpj: string): Promise<CnpjLookupResult> {
    const { data } = await http.post<unknown>('/auth/cnpj-lookup', { cnpj }, AUTH)
    return cnpjLookupEnvelope.parse(data).data
  },

  async refresh(): Promise<AuthResponse> {
    const { data } = await http.post<unknown>('/auth/refresh', undefined, AUTH)
    return parseAuth(data)
  },

  async logout(): Promise<void> {
    // 204 without body: nothing to validate
    await http.post('/auth/logout', undefined, AUTH)
  },
}
