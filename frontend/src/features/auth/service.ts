import { http } from '@/shared/api/client'
import { successEnvelope } from '@/shared/api/envelope'

import { endOthersResultSchema, myAccountSchema, mySessionsSchema } from './schemas/account.schema'
import { cnpjLookupResultSchema } from './schemas/cnpj-lookup.schema'
import { authResponseSchema, loginResponseSchema, sessionStepSchema } from './schemas/session.schema'
import type {
  AuthResponse,
  ChangePasswordPayload,
  ChangeMyPasswordPayload,
  CnpjLookupResult,
  EndOthersResult,
  MyAccount,
  MySession,
  LoginPayload,
  LoginResponse,
  RegisterPayload,
  SessionStep,
  UpdateMyProfilePayload,
} from './types'

// A 401 from an auth route means wrong credentials, a dead session or an expired
// password step, never an expired access token: the interceptor must not try a refresh.
const AUTH = { skipAuthRefresh: true } as const

const authEnvelope = successEnvelope(authResponseSchema)
const loginEnvelope = successEnvelope(loginResponseSchema)
const sessionStepEnvelope = successEnvelope(sessionStepSchema)
const cnpjLookupEnvelope = successEnvelope(cnpjLookupResultSchema)
const myAccountEnvelope = successEnvelope(myAccountSchema)
const sessionsEnvelope = successEnvelope(mySessionsSchema)
const endOthersEnvelope = successEnvelope(endOthersResultSchema)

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

  // --- Minha Conta (Auth 20, 21 and 23): signed-in routes, with the usual refresh ---------

  async getMe(): Promise<MyAccount> {
    const { data } = await http.get<unknown>('/auth/me')
    return myAccountEnvelope.parse(data).data
  },

  async updateMe(payload: UpdateMyProfilePayload): Promise<MyAccount> {
    const { data } = await http.patch<unknown>('/auth/me', payload)
    return myAccountEnvelope.parse(data).data
  },

  /** The current session stays and gets a new token; the others end (Auth 21). */
  async changeMyPassword(payload: ChangeMyPasswordPayload): Promise<AuthResponse> {
    const { data } = await http.post<unknown>('/auth/me/password', payload)
    return parseAuth(data)
  },

  async listSessions(): Promise<MySession[]> {
    const { data } = await http.get<unknown>('/auth/sessions')
    return sessionsEnvelope.parse(data).data
  },

  async endSession(sessionId: string): Promise<void> {
    // 204 without body: nothing to validate
    await http.delete(`/auth/sessions/${sessionId}`)
  },

  async endOtherSessions(): Promise<EndOthersResult> {
    const { data } = await http.post<unknown>('/auth/sessions/end-others')
    return endOthersEnvelope.parse(data).data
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
