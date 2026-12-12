import { http } from '@/shared/api/client'
import { successEnvelope } from '@/shared/api/envelope'

import { resetDoneSchema, resetRequestedSchema, resetStepSchema } from './schemas/password-reset.schema'
import { authResponseSchema, loginResponseSchema, sessionStepSchema } from './schemas/session.schema'
import type {
  AuthResponse,
  ChangeOwnPasswordPayload,
  ChangePasswordPayload,
  ConfirmPasswordResetPayload,
  LoginPayload,
  LoginResponse,
  RegisterPayload,
  ResetDone,
  ResetRequested,
  ResetStep,
  SessionStep,
  VerifyResetCodePayload,
} from './types'

// A 401 from an auth route means wrong credentials, a dead session or an expired
// password step, never an expired access token: the interceptor must not try a refresh.
const AUTH = { skipAuthRefresh: true } as const

const authEnvelope = successEnvelope(authResponseSchema)
const loginEnvelope = successEnvelope(loginResponseSchema)
const sessionStepEnvelope = successEnvelope(sessionStepSchema)
const resetRequestedEnvelope = successEnvelope(resetRequestedSchema)
const resetStepEnvelope = successEnvelope(resetStepSchema)
const resetDoneEnvelope = successEnvelope(resetDoneSchema)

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

  /**
   * Signed-in password change (Auth 18 §4). A Bearer route: no skipAuthRefresh, an expired
   * access token is renewed and the request repeated. 204 without body: nothing to validate.
   */
  async changeOwnPassword(payload: ChangeOwnPasswordPayload): Promise<void> {
    await http.post('/auth/me/password', payload)
  },

  /** Always 200, whether or not the account exists (Auth 19 §4.1). */
  async requestPasswordReset(email: string): Promise<ResetRequested> {
    const { data } = await http.post<unknown>('/auth/password-reset/request', { email }, AUTH)
    return resetRequestedEnvelope.parse(data).data
  },

  /** A valid code becomes a step token, kept only in memory (Auth 19 §4.2). */
  async verifyPasswordReset(payload: VerifyResetCodePayload): Promise<ResetStep> {
    const { data } = await http.post<unknown>('/auth/password-reset/verify', payload, AUTH)
    return resetStepEnvelope.parse(data).data
  },

  /** New password. No session: the caller goes to the login (Auth 19 §4.3). */
  async confirmPasswordReset(payload: ConfirmPasswordResetPayload): Promise<ResetDone> {
    const { data } = await http.post<unknown>('/auth/password-reset/confirm', payload, AUTH)
    return resetDoneEnvelope.parse(data).data
  },

  async register(payload: RegisterPayload): Promise<AuthResponse> {
    const { data } = await http.post<unknown>('/auth/register', payload, AUTH)
    return parseAuth(data)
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
