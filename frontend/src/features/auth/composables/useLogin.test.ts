import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount } from '@vue/test-utils'
import { AxiosError, AxiosHeaders, type AxiosResponse } from 'axios'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { defineComponent } from 'vue'
import { createMemoryHistory, createRouter, type Router } from 'vue-router'

import { authService } from '../service'
import { useAuthStore } from '../store'
import type { SessionStep } from '../types'
import { useLogin } from './useLogin'

const authResponse: SessionStep = {
  next_step: 'session',
  access_token: 'access-1',
  token_type: 'bearer',
  user: { id: '3fa85f64-5717-4562-b3fc-2c963f66afa6', name: 'Carlos', email: 'c@ristoapp.com' },
  company: { id: '7d9b6264-b522-4ef8-a28a-8141443f8c85', trade_name: 'Matriz', role: 'admin', is_owner: false },
}

const values = { email: '  c@ristoapp.com  ', password: 'senha-certa', rememberMe: true }

function apiError(status: number, code: string, fields: Record<string, string> = {}) {
  const config = { headers: new AxiosHeaders() }
  const [field, message] = Object.entries(fields)[0] ?? [null, 'Mensagem da API.']
  const data = {
    success: false,
    error: { code, message: code === 'VALIDATION_ERROR' ? 'Verifique os campos destacados.' : message, field: null, details: field ? [{ field, message }] : [] },
  }
  const response = { status, data, statusText: '', headers: {}, config } as AxiosResponse
  return new AxiosError('Request failed', 'ERR_BAD_RESPONSE', config, {}, response)
}

let router: Router
let queryClient: QueryClient

async function setup(initialPath = '/login') {
  router = createRouter({
    history: createMemoryHistory(),
    routes: [
      { path: '/', name: 'inicio', component: { template: '<div />' } },
      { path: '/login', name: 'login', component: { template: '<div />' } },
      { path: '/cadastro', name: 'register', component: { template: '<div />' } },
      { path: '/estoque', component: { template: '<div />' } },
      { path: '/nova-senha', name: 'change-password', component: { template: '<div />' } },
    ],
  })
  await router.push(initialPath)
  queryClient = new QueryClient()
  let api!: ReturnType<typeof useLogin>
  mount(
    defineComponent({
      setup() {
        api = useLogin()
        return () => null
      },
    }),
    { global: { plugins: [router, [VueQueryPlugin, { queryClient }]] } },
  )
  return api
}

beforeEach(() => {
  setActivePinia(createPinia())
})

afterEach(() => {
  vi.restoreAllMocks()
})

describe('useLogin', () => {
  it('stores the session and replaces the route with home', async () => {
    // case 16
    vi.spyOn(authService, 'login').mockResolvedValue(authResponse)
    const { submit } = await setup()
    const replace = vi.spyOn(router, 'replace')

    await expect(submit(values)).resolves.toBeNull()

    expect(useAuthStore().accessToken).toBe('access-1')
    expect(replace).toHaveBeenCalledWith({ name: 'inicio' })
  })

  it('follows a valid redirect', async () => {
    // case 17
    vi.spyOn(authService, 'login').mockResolvedValue(authResponse)
    const { submit } = await setup('/login?redirect=/estoque')
    const replace = vi.spyOn(router, 'replace')

    await submit(values)

    expect(replace).toHaveBeenCalledWith('/estoque')
  })

  it('ignores an external redirect', async () => {
    // case 18
    vi.spyOn(authService, 'login').mockResolvedValue(authResponse)
    const { submit } = await setup('/login?redirect=//site-falso.com')
    const replace = vi.spyOn(router, 'replace')

    await submit(values)

    expect(replace).toHaveBeenCalledWith({ name: 'inicio' })
  })

  it('sends the API payload with a trimmed e-mail', async () => {
    // case 19
    const login = vi.spyOn(authService, 'login').mockResolvedValue(authResponse)
    const { submit } = await setup()

    await submit(values)

    expect(login.mock.calls[0][0]).toEqual({
      email: 'c@ristoapp.com',
      password: 'senha-certa',
      remember_me: true,
    })
  })

  it('asks to clear the password and focus it on wrong credentials', async () => {
    // case 20
    vi.spyOn(authService, 'login').mockRejectedValue(apiError(401, 'INVALID_CREDENTIALS'))
    const { submit } = await setup()

    await expect(submit(values)).resolves.toEqual({
      alert: 'Mensagem da API.',
      fields: {},
      focus: 'password',
      clearPassword: true,
    })
    expect(useAuthStore().accessToken).toBeNull()
  })

  it.each(['NO_ACTIVE_COMPANY', 'ACCOUNT_DISABLED'])('clears the password on %s', async (code) => {
    // case 21
    vi.spyOn(authService, 'login').mockRejectedValue(apiError(403, code))
    const { submit } = await setup()

    await expect(submit(values)).resolves.toEqual({
      alert: 'Mensagem da API.',
      fields: {},
      focus: null,
      clearPassword: true,
    })
  })

  it('keeps the password on a network error', async () => {
    // case 22
    vi.spyOn(authService, 'login').mockRejectedValue(new AxiosError('Network Error', 'ERR_NETWORK'))
    const { submit } = await setup()

    await expect(submit(values)).resolves.toEqual({
      alert: 'Não foi possível conectar ao servidor. Verifique sua conexão.',
      fields: {},
      focus: null,
      clearPassword: false,
    })
  })

  it('maps field errors of a validation error', async () => {
    // case 23
    vi.spyOn(authService, 'login').mockRejectedValue(
      apiError(422, 'VALIDATION_ERROR', { email: 'E-mail inválido.' }),
    )
    const { submit } = await setup()

    await expect(submit(values)).resolves.toEqual({
      alert: null,
      fields: { email: 'E-mail inválido.', password: undefined },
      focus: 'email',
      clearPassword: false,
    })
  })

  it('keeps no mutation variables (the password) in the query cache', async () => {
    // case 24
    vi.spyOn(authService, 'login').mockRejectedValue(apiError(401, 'INVALID_CREDENTIALS'))
    const { submit } = await setup()

    await submit(values)
    await flushPromises()
    await new Promise((resolve) => setTimeout(resolve, 0))

    const cached = queryClient.getMutationCache().getAll()
    expect(cached.filter((mutation) => mutation.state.variables !== undefined)).toEqual([])
  })

  it('exposes the pending state', async () => {
    let resolve!: (value: SessionStep) => void
    vi.spyOn(authService, 'login').mockReturnValue(new Promise((r) => (resolve = r)))
    const { submit, isPending } = await setup()

    const pending = submit(values)
    await flushPromises()
    expect(isPending.value).toBe(true)

    resolve(authResponse)
    await pending
    expect(isPending.value).toBe(false)
  })

  describe('password step (Spec 15 §7.2)', () => {
    const step = { next_step: 'change_password' as const, challenge_token: 'step-token', expires_in: 600 }

    it('opens the session on the session step', async () => {
      // Spec 15 case 18
      vi.spyOn(authService, 'login').mockResolvedValue(authResponse)
      const { submit } = await setup()
      const replace = vi.spyOn(router, 'replace')

      await submit(values)

      expect(useAuthStore().isAuthenticated).toBe(true)
      expect(replace).toHaveBeenCalledWith({ name: 'inicio' })
    })

    it('starts the step without a session and goes to the password screen', async () => {
      // Spec 15 case 19
      vi.spyOn(authService, 'login').mockResolvedValue(step)
      const { submit } = await setup()
      const auth = useAuthStore()
      const setSession = vi.spyOn(auth, 'setSession')
      const replace = vi.spyOn(router, 'replace')

      await expect(submit(values)).resolves.toBeNull()

      expect(auth.passwordChallenge?.token).toBe('step-token')
      expect(auth.passwordChallenge?.email).toBe('c@ristoapp.com')
      expect(setSession).not.toHaveBeenCalled()
      expect(auth.isAuthenticated).toBe(false)
      expect(replace).toHaveBeenCalledWith({ name: 'change-password', query: {} })
    })

    it('takes a valid redirect to the password screen', async () => {
      // Spec 15 case 20
      vi.spyOn(authService, 'login').mockResolvedValue(step)
      const { submit } = await setup('/login?redirect=/estoque')
      const replace = vi.spyOn(router, 'replace')

      await submit(values)

      expect(replace).toHaveBeenCalledWith({ name: 'change-password', query: { redirect: '/estoque' } })
    })

    it('drops an external redirect', async () => {
      // Spec 15 case 21
      vi.spyOn(authService, 'login').mockResolvedValue(step)
      const { submit } = await setup('/login?redirect=//x.com')
      const replace = vi.spyOn(router, 'replace')

      await submit(values)

      expect(replace).toHaveBeenCalledWith({ name: 'change-password', query: {} })
    })

    it('shows the API message and clears the password on an expired temporary password', async () => {
      // Spec 15 case 22
      vi.spyOn(authService, 'login').mockRejectedValue(apiError(403, 'TEMPORARY_PASSWORD_EXPIRED'))
      const { submit } = await setup()

      await expect(submit(values)).resolves.toEqual({
        alert: 'Mensagem da API.',
        fields: {},
        focus: null,
        clearPassword: true,
      })
    })
  })
})
