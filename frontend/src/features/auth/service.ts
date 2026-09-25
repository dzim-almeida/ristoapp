import { http } from '@/shared/api/client'
import { successEnvelope } from '@/shared/api/envelope'

import { authResponseSchema } from './schemas/session.schema'
import type { AuthResponse, LoginPayload, RegisterPayload } from './types'

// A 401 from an auth route means wrong credentials or a dead session, never an
// expired access token: the interceptor must not try a refresh.
const AUTH = { skipAuthRefresh: true } as const

const authEnvelope = successEnvelope(authResponseSchema)

// `unknown` until parsed: the only way to get an AuthResponse is through the schema.
function parseAuth(body: unknown): AuthResponse {
  return authEnvelope.parse(body).data
}

export const authService = {
  async login(payload: LoginPayload): Promise<AuthResponse> {
    const { data } = await http.post<unknown>('/auth/login', payload, AUTH)
    return parseAuth(data)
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
