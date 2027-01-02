import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { AxiosError, AxiosHeaders, type AxiosResponse } from 'axios'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { defineComponent } from 'vue'
import { createMemoryHistory, createRouter, type Router } from 'vue-router'

import { STEP_EXPIRED_MESSAGE } from '../constants'
import { authService } from '../service'
import { useAuthStore } from '../store'
import type { SessionStep } from '../types'
import { useChangePassword } from './useChangePassword'

const EMAIL = 'funcionario@ristoapp.com.br'
const NOW = new Date('2026-10-01T12:00:00Z')

const session: SessionStep = {
  next_step: 'session',
  access_token: 'access-1',
  token_type: 'bearer',
  user: { id: '3fa85f64-5717-4562-b3fc-2c963f66afa6', name: 'Funcionário', email: EMAIL },
  company: { id: '7d9b6264-b522-4ef8-a28a-8141443f8c85', trade_name: 'Matriz', role: 'cook', is_owner: false },
}

const values = { newPassword: 'MinhaSenha123', confirmPassword: 'MinhaSenha123', acceptTerms: true }

function apiError(status: number, code: string, field?: string): AxiosError {
  const config = { headers: new AxiosHeaders() }
  const message = `Mensagem de ${code}.`
  const data = {
    success: false,
    error: { code, message, field: field ?? null, details: field ? [{ field, message }] : [] },
  }
  const response = { status, data, statusText: '', headers: {}, config } as AxiosResponse
  return new AxiosError('Request failed', 'ERR_BAD_RESPONSE', config, {}, response)
}

let router: Router
let wrapper: VueWrapper | undefined

async function setup(path = '/nova-senha', expiresIn = 600) {
  router = createRouter({
    history: createMemoryHistory(),
    routes: [
      { path: '/', name: 'inicio', component: { template: '<div />' } },
      { path: '/login', name: 'login', component: { template: '<div />' } },
      { path: '/estoque', component: { template: '<div />' } },
      { path: '/nova-senha', name: 'change-password', component: { template: '<div />' } },
    ],
  })
  await router.push(path)
  const auth = useAuthStore()
  auth.startPasswordChallenge({ next_step: 'change_password', challenge_token: 'step-token', expires_in: expiresIn }, EMAIL)
  let api!: ReturnType<typeof useChangePassword>
  wrapper = mount(
    defineComponent({
      setup() {
        api = useChangePassword()
        return () => null
      },
    }),
    { global: { plugins: [router, [VueQueryPlugin, { queryClient: new QueryClient() }]] } },
  )
  const replace = vi.spyOn(router, 'replace')
  return { api, auth, replace }
}

const loginWith = (notice?: string) => ({
  name: 'login',
  query: {},
  state: notice ? { email: EMAIL, notice } : { email: EMAIL },
})

beforeEach(() => {
  setActivePinia(createPinia())
  vi.useFakeTimers({ now: NOW, shouldAdvanceTime: true })
})

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
  vi.useRealTimers()
  vi.restoreAllMocks()
})

describe('useChangePassword', () => {
  it('changes the password, opens the session and goes to the dashboard', async () => {
    // case 23
    const change = vi.spyOn(authService, 'changePassword').mockResolvedValue(session)
    const { api, auth, replace } = await setup()

    await expect(api.submit(values)).resolves.toBeNull()

    expect(change.mock.calls[0]![0]).toEqual({
      challenge_token: 'step-token',
      new_password: 'MinhaSenha123',
      accept_terms: true,
    })
    expect(auth.isAuthenticated).toBe(true)
    expect(auth.passwordChallenge).toBeNull()
    expect(replace).toHaveBeenCalledWith({ name: 'inicio' })
  })

  it('follows the redirect brought from the login', async () => {
    // case 24
    vi.spyOn(authService, 'changePassword').mockResolvedValue(session)
    const { api, replace } = await setup('/nova-senha?redirect=/estoque')

    await api.submit(values)

    expect(replace).toHaveBeenCalledWith('/estoque')
  })

  it('puts PASSWORD_REUSED under the new password and clears both fields', async () => {
    // case 25
    vi.spyOn(authService, 'changePassword').mockRejectedValue(apiError(422, 'PASSWORD_REUSED', 'new_password'))
    const { api } = await setup()

    await expect(api.submit(values)).resolves.toEqual({
      alert: null,
      fields: { newPassword: 'Mensagem de PASSWORD_REUSED.' },
      focus: 'newPassword',
      clearPasswords: true,
    })
  })

  it('maps the field errors of a validation error', async () => {
    // case 26
    vi.spyOn(authService, 'changePassword').mockRejectedValue(apiError(422, 'VALIDATION_ERROR', 'accept_terms'))
    const { api } = await setup()

    await expect(api.submit(values)).resolves.toEqual({
      alert: null,
      fields: { acceptTerms: 'Mensagem de VALIDATION_ERROR.' },
      focus: 'acceptTerms',
      clearPasswords: false,
    })
  })

  it.each([
    ['STEP_TOKEN_INVALID (case 27)', 401, 'STEP_TOKEN_INVALID'],
    ['TEMPORARY_PASSWORD_EXPIRED (case 28)', 403, 'TEMPORARY_PASSWORD_EXPIRED'],
    ['ACCOUNT_DISABLED (case 29)', 403, 'ACCOUNT_DISABLED'],
  ])('%s ends the step and goes to the login with the message', async (_, status, code) => {
    vi.spyOn(authService, 'changePassword').mockRejectedValue(apiError(status, code))
    const { api, auth, replace } = await setup()

    await expect(api.submit(values)).resolves.toBeNull()

    expect(auth.passwordChallenge).toBeNull()
    expect(replace).toHaveBeenCalledWith(loginWith(`Mensagem de ${code}.`))
  })

  it('keeps the step and the passwords on a network error', async () => {
    // case 30
    vi.spyOn(authService, 'changePassword').mockRejectedValue(new AxiosError('Network Error', 'ERR_NETWORK'))
    const { api, auth } = await setup()

    await expect(api.submit(values)).resolves.toEqual({
      alert: 'Não foi possível conectar ao servidor. Verifique sua conexão.',
      fields: {},
      focus: null,
      clearPasswords: false,
    })
    expect(auth.passwordChallenge).not.toBeNull()
  })

  it('does not call the API with an expired step', async () => {
    // case 31
    const change = vi.spyOn(authService, 'changePassword')
    const { api, replace } = await setup('/nova-senha', 3)

    await api.submit(values)

    expect(change).not.toHaveBeenCalled()
    expect(replace).toHaveBeenCalledWith(loginWith(STEP_EXPIRED_MESSAGE))
  })

  it('cancel goes back to the login with the e-mail and no notice', async () => {
    // case 32
    const { api, auth, replace } = await setup()

    await api.cancel()

    expect(auth.passwordChallenge).toBeNull()
    expect(replace).toHaveBeenCalledWith(loginWith())
  })

  it('warns 60 seconds before the end of the step', async () => {
    // case 33
    const { api } = await setup()

    await vi.advanceTimersByTimeAsync(539_000)
    expect(api.expiresSoon.value).toBe(false)
    await vi.advanceTimersByTimeAsync(1_000)
    expect(api.expiresSoon.value).toBe(true)
  })

  it('goes back to the login when the step ends', async () => {
    // case 34
    const { replace } = await setup()

    await vi.advanceTimersByTimeAsync(600_000)

    expect(replace).toHaveBeenCalledWith(loginWith(STEP_EXPIRED_MESSAGE))
  })

  it('waits for a submit in progress when the step ends', async () => {
    // case 35
    let answer!: (value: SessionStep) => void
    vi.spyOn(authService, 'changePassword').mockReturnValue(new Promise((resolve) => (answer = resolve)))
    const { api, replace } = await setup('/nova-senha', 60)

    const pending = api.submit(values)
    await vi.advanceTimersByTimeAsync(60_000)
    expect(replace).not.toHaveBeenCalled()

    answer(session)
    await pending
    expect(replace).toHaveBeenCalledWith({ name: 'inicio' })
    expect(replace).toHaveBeenCalledTimes(1)
  })

  it('cancels the timers when the screen goes away', async () => {
    // case 36
    const { replace } = await setup()

    wrapper!.unmount()
    wrapper = undefined
    await vi.advanceTimersByTimeAsync(600_000)
    await flushPromises()

    expect(replace).not.toHaveBeenCalled()
  })
})
