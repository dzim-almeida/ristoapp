import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount } from '@vue/test-utils'
import { AxiosError, AxiosHeaders, type AxiosResponse } from 'axios'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { defineComponent } from 'vue'
import { createMemoryHistory, createRouter, type Router } from 'vue-router'

import type { RegisterFormValues } from '../schemas/register.schema'
import { authService } from '../service'
import { useAuthStore } from '../store'
import type { AuthResponse } from '../types'
import { useRegister } from './useRegister'

const authResponse: AuthResponse = {
  access_token: 'access-1',
  token_type: 'bearer',
  user: { id: '3fa85f64-5717-4562-b3fc-2c963f66afa6', name: 'Carlos', email: 'c@ristoapp.com' },
  company: { id: '7d9b6264-b522-4ef8-a28a-8141443f8c85', trade_name: 'Bella', role: 'admin', is_owner: false },
}

const values: RegisterFormValues = {
  name: '  Carlos André Silveira ',
  email: ' helena@seurestaurante.com ',
  phone: '(11) 98765-4321',
  password: 'uma-senha-longa',
  tradeName: ' Bistrô & Trattoria Bella ',
  cnpj: '12.abc.345/01de-35',
  acceptTerms: true,
}

function apiError(status: number, code: string, message: string, details: { field: string; message: string }[] = [], field: string | null = null) {
  const config = { headers: new AxiosHeaders() }
  const data = { success: false, error: { code, message, field, details } }
  const response = { status, data, statusText: '', headers: {}, config } as AxiosResponse
  return new AxiosError('Request failed', 'ERR_BAD_RESPONSE', config, {}, response)
}

let router: Router
let queryClient: QueryClient

async function setup() {
  router = createRouter({
    history: createMemoryHistory(),
    routes: [
      { path: '/', name: 'inicio', component: { template: '<div />' } },
      { path: '/cadastro', name: 'register', component: { template: '<div />' } },
    ],
  })
  await router.push('/cadastro')
  queryClient = new QueryClient()
  let api!: ReturnType<typeof useRegister>
  mount(
    defineComponent({
      setup() {
        api = useRegister()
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

describe('useRegister', () => {
  it('stores the session and replaces the route with home', async () => {
    // case 29
    vi.spyOn(authService, 'register').mockResolvedValue(authResponse)
    const { submit } = await setup()
    const replace = vi.spyOn(router, 'replace')

    await expect(submit(values)).resolves.toBeNull()

    expect(useAuthStore().accessToken).toBe('access-1')
    expect(replace).toHaveBeenCalledWith({ name: 'inicio' })
  })

  it('sends the API payload without masks and with API field names', async () => {
    // case 30
    const register = vi.spyOn(authService, 'register').mockResolvedValue(authResponse)
    const { submit } = await setup()

    await submit(values)

    expect(register.mock.calls[0][0]).toEqual({
      name: 'Carlos André Silveira',
      email: 'helena@seurestaurante.com',
      phone: '11987654321',
      password: 'uma-senha-longa',
      trade_name: 'Bistrô & Trattoria Bella',
      cnpj: '12ABC34501DE35',
      accept_terms: true,
    })
  })

  it('puts a duplicated e-mail on the e-mail field', async () => {
    // case 31
    vi.spyOn(authService, 'register').mockRejectedValue(
      apiError(409, 'EMAIL_ALREADY_REGISTERED', 'Este e-mail já está cadastrado.', [], 'email'),
    )
    const { submit } = await setup()

    await expect(submit(values)).resolves.toEqual({
      alert: null,
      fields: { email: 'Este e-mail já está cadastrado.' },
      focus: 'email',
      code: 'EMAIL_ALREADY_REGISTERED',
    })
  })

  it('puts a duplicated CNPJ on the CNPJ field', async () => {
    // case 32
    vi.spyOn(authService, 'register').mockRejectedValue(
      apiError(409, 'CNPJ_ALREADY_REGISTERED', 'Este CNPJ já está cadastrado.', [], 'cnpj'),
    )
    const { submit } = await setup()

    const feedback = await submit(values)

    expect(feedback?.fields).toEqual({ cnpj: 'Este CNPJ já está cadastrado.' })
    expect(feedback?.focus).toBe('cnpj')
  })

  it('maps API field names to form field names', async () => {
    // case 33
    vi.spyOn(authService, 'register').mockRejectedValue(
      apiError(422, 'VALIDATION_ERROR', 'Verifique os campos destacados.', [
        { field: 'trade_name', message: 'Nome fantasia inválido.' },
      ]),
    )
    const { submit } = await setup()

    const feedback = await submit(values)

    expect(feedback?.fields).toEqual({ tradeName: 'Nome fantasia inválido.' })
    expect(feedback?.alert).toBeNull()
  })

  it('focuses the first invalid field in screen order', async () => {
    // case 34
    vi.spyOn(authService, 'register').mockRejectedValue(
      apiError(422, 'VALIDATION_ERROR', 'Verifique os campos destacados.', [
        { field: 'cnpj', message: 'CNPJ inválido.' },
        { field: 'phone', message: 'Telefone inválido.' },
      ]),
    )
    const { submit } = await setup()

    expect((await submit(values))?.focus).toBe('phone')
  })

  it('shows an alert on a network error', async () => {
    // case 35
    vi.spyOn(authService, 'register').mockRejectedValue(new AxiosError('Network Error', 'ERR_NETWORK'))
    const { submit } = await setup()

    await expect(submit(values)).resolves.toEqual({
      alert: 'Não foi possível conectar ao servidor. Verifique sua conexão.',
      fields: {},
      focus: null,
      code: 'NETWORK_ERROR',
    })
  })

  it('keeps no mutation variables (the password) in the query cache', async () => {
    // case 36
    vi.spyOn(authService, 'register').mockRejectedValue(new AxiosError('Network Error', 'ERR_NETWORK'))
    const { submit } = await setup()

    await submit(values)
    await flushPromises()
    await new Promise((resolve) => setTimeout(resolve, 0))

    const cached = queryClient.getMutationCache().getAll()
    expect(cached.filter((mutation) => mutation.state.variables !== undefined)).toEqual([])
  })
})
