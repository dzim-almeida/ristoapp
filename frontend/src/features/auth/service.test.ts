import MockAdapter from 'axios-mock-adapter'
import { afterEach, beforeEach, describe, expect, it } from 'vitest'
import { ZodError } from 'zod'

import { http } from '@/shared/api/client'
import { toApiError } from '@/shared/api/errors'
import { configureSession } from '@/shared/api/session'

import { authService } from './service'

const mock = new MockAdapter(http)

const authResponse = {
  access_token: 'token',
  token_type: 'bearer',
  user: { id: '3fa85f64-5717-4562-b3fc-2c963f66afa6', name: 'Carlos', email: 'c@ristoapp.com' },
  company: { id: '7d9b6264-b522-4ef8-a28a-8141443f8c85', trade_name: 'Matriz', role: 'admin' },
}

beforeEach(() => {
  configureSession({
    getAccessToken: () => null,
    refreshSession: () => Promise.reject(new Error('no refresh in these tests')),
    onSessionExpired: () => {},
  })
})

afterEach(() => {
  mock.reset()
})

describe('authService', () => {
  it('returns the validated auth response on login', async () => {
    // case 29
    mock.onPost('/auth/login').reply(200, { success: true, data: { next_step: 'session', ...authResponse } })

    const result = await authService.login({ email: 'c@ristoapp.com', password: 'x', remember_me: true })

    expect(result).toEqual({ next_step: 'session', ...authResponse })
    expect(JSON.parse(mock.history.post[0].data)).toEqual({
      email: 'c@ristoapp.com',
      password: 'x',
      remember_me: true,
    })
  })

  it('rejects a success response outside the contract', async () => {
    // case 30
    mock.onPost('/auth/login').reply(200, { success: true, data: { next_step: 'session', ...authResponse, user: null } })

    const error = await authService.login({ email: 'c@ristoapp.com', password: 'x', remember_me: false }).catch((e: unknown) => e)

    expect(error).toBeInstanceOf(ZodError)
    expect(toApiError(error).code).toBe('INVALID_RESPONSE')
  })

  it('changes the password with the step token in the body and returns the session', async () => {
    // Spec 15 §7.1
    mock.onPost('/auth/change-password').reply(200, { success: true, data: { next_step: 'session', ...authResponse } })

    const result = await authService.changePassword({
      challenge_token: 'step-token',
      new_password: 'SenhaNova123',
      accept_terms: true,
    })

    expect(result).toEqual({ next_step: 'session', ...authResponse })
    expect(JSON.parse(mock.history.post[0].data)).toEqual({
      challenge_token: 'step-token',
      new_password: 'SenhaNova123',
      accept_terms: true,
    })
    expect(mock.history.post[0].headers?.Authorization).toBeUndefined()
  })

  it('resolves logout without a body', async () => {
    // case 31
    mock.onPost('/auth/logout').reply(204)

    await expect(authService.logout()).resolves.toBeUndefined()
  })

  it.each([
    ['register', () => authService.register({
      name: 'Carlos', email: 'c@ristoapp.com', phone: '11987654321', password: 'uma-senha-longa',
      corporate_name: 'Matriz Ltda.', trade_name: 'Matriz', cnpj: '11222333000181', address: null, accept_terms: true,
    })],
    ['refresh', () => authService.refresh()],
  ])('%s validates the envelope and returns the data', async (_name, call) => {
    mock.onPost(/\/auth\/(register|refresh)/).reply(200, { success: true, data: authResponse })

    await expect(call()).resolves.toEqual(authResponse)
  })

  it('flags every auth request to skip the automatic refresh', async () => {
    // Spec 15 §7.1: a 401 STEP_TOKEN_INVALID of /auth/change-password must not trigger a refresh
    mock.onPost('/auth/logout').reply(204)
    mock.onPost(/\/auth\//).reply(200, { success: true, data: { next_step: 'session', ...authResponse } })

    await authService.login({ email: 'c@ristoapp.com', password: 'x', remember_me: false })
    await authService.changePassword({ challenge_token: 'step', new_password: 'SenhaNova123', accept_terms: true })
    await authService.refresh()
    await authService.logout()

    expect(mock.history.post.every((request) => request.skipAuthRefresh === true)).toBe(true)
  })

  it('looks up a CNPJ and returns the validated result (Auth 22)', async () => {
    const found = {
      status: 'found',
      corporate_name: 'La Piazza Restaurante Ltda.',
      trade_name: 'La Piazza',
      address: {
        zip_code: '63500000',
        street: 'Rua Floriano Peixoto',
        number: '120',
        complement: null,
        district: 'Centro',
        city: 'Iguatu',
        state: 'CE',
      },
    }
    mock.onPost('/auth/cnpj-lookup').reply(200, { success: true, data: found })

    const result = await authService.lookupCnpj('11222333000181')

    expect(result).toEqual(found)
    expect(JSON.parse(mock.history.post[0].data)).toEqual({ cnpj: '11222333000181' })
  })

  it('rejects a lookup status outside the contract (Auth 22)', async () => {
    mock.onPost('/auth/cnpj-lookup').reply(200, { success: true, data: { status: 'maybe' } })

    const error = await authService.lookupCnpj('11222333000181').catch((e: unknown) => e)

    expect(toApiError(error).code).toBe('INVALID_RESPONSE')
  })

  describe('Minha Conta (Auth 23)', () => {
    const me = {
      id: '3fa85f64-5717-4562-b3fc-2c963f66afa6',
      name: 'Carlos André',
      email: 'c@ristoapp.com',
      phone: null,
      role: 'admin',
      joined_at: '2023-01-10T12:00:00Z',
      company: { id: '7d9b6264-b522-4ef8-a28a-8141443f8c85', display_name: 'La Piazza' },
      terms: { version: '2026-09', accepted_at: '2026-09-15T17:02:00Z' },
    }
    const session = {
      id: '1b4e28ba-2fa1-41d2-883f-0016d3cca427',
      device_label: 'Chrome · Windows',
      last_activity_at: '2026-12-02T10:00:00Z',
      expires_at: '2026-12-09T10:00:00Z',
      is_current: true,
    }

    it('reads and saves the own profile', async () => {
      mock.onGet('/auth/me').reply(200, { success: true, data: me })
      mock.onPatch('/auth/me').reply(200, { success: true, data: { ...me, name: 'Carlos' } })

      expect(await authService.getMe()).toEqual(me)
      expect((await authService.updateMe({ name: 'Carlos', phone: null })).name).toBe('Carlos')
      expect(JSON.parse(mock.history.patch[0].data)).toEqual({ name: 'Carlos', phone: null })
    })

    it('changes the own password and returns the session', async () => {
      mock.onPost('/auth/me/password').reply(200, { success: true, data: authResponse })

      await expect(authService.changeMyPassword({ current_password: 'a', new_password: 'b-senha-longa' })).resolves.toEqual(authResponse)
      expect(JSON.parse(mock.history.post[0].data)).toEqual({ current_password: 'a', new_password: 'b-senha-longa' })
    })

    it('lists, ends one and ends the other sessions', async () => {
      mock.onGet('/auth/sessions').reply(200, { success: true, data: [session] })
      mock.onDelete(`/auth/sessions/${session.id}`).reply(204)
      mock.onPost('/auth/sessions/end-others').reply(200, { success: true, data: { ended: 2 } })

      expect(await authService.listSessions()).toEqual([session])
      await expect(authService.endSession(session.id)).resolves.toBeUndefined()
      expect(await authService.endOtherSessions()).toEqual({ ended: 2 })
      // Signed-in routes: an expired access token refreshes as anywhere else
      expect(mock.history.get[0]!.skipAuthRefresh).toBeUndefined()
    })
  })
})
