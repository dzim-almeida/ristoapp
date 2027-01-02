import { AxiosError, AxiosHeaders, type AxiosResponse } from 'axios'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { createMemoryHistory, type Router } from 'vue-router'

import { installAuthGuard } from '@/features/auth/route'
import { authService } from '@/features/auth/service'
import { useAuthStore } from '@/features/auth/store'
import { createAppRouter } from '@/router'

import { LOT_ROUTE_NAME, LOTS_ROUTE_NAME, NEW_PRODUCTION_ROUTE_NAME, PRODUCTION_OVERVIEW_ROUTE_NAME } from './route'

// The tests check where the router goes, not what it renders (tdd §5.2)
vi.mock('@/shared/layout/MainLayout/MainLayout.vue', () => ({ default: { render: () => null } }))
vi.mock('./views/LotsView.vue', () => ({ default: { render: () => null } }))
vi.mock('./views/LotDetailView.vue', () => ({ default: { render: () => null } }))
vi.mock('@/features/auth/views/LoginView.vue', () => ({ default: { render: () => null } }))

const LOT_ID = '7d0f3c4e-1a2b-4c5d-8e9f-0a1b2c3d4e5f'

function sessionInvalid(): AxiosError {
  const config = { headers: new AxiosHeaders() }
  const data = { success: false, error: { code: 'SESSION_INVALID', message: 'x', field: null, details: [] } }
  const response = { status: 401, data, statusText: '', headers: {}, config } as AxiosResponse
  return new AxiosError('Request failed', 'ERR_BAD_REQUEST', config, {}, response)
}

let router: Router

beforeEach(() => {
  setActivePinia(createPinia())
  router = createAppRouter(createMemoryHistory(), { reload: vi.fn() })
  installAuthGuard(router)
})

afterEach(() => vi.restoreAllMocks())

describe('production lot routes', () => {
  it('opens the lots page inside Produções', async () => {
    vi.spyOn(authService, 'refresh').mockResolvedValue({
      access_token: 'a',
      token_type: 'bearer',
      user: { id: '3fa85f64-5717-4562-b3fc-2c963f66afa6', name: 'Ana Souza', email: 'ana@ristoapp.com.br' },
      company: { id: '7d9b6264-b522-4ef8-a28a-8141443f8c85', trade_name: 'Matriz', role: 'cook', is_owner: false },
    })
    await router.push('/producao/lotes')
    expect(router.currentRoute.value.name).toBe(LOTS_ROUTE_NAME)
    expect(router.currentRoute.value.matched.map((record) => record.meta.title).filter(Boolean)).toEqual([
      'Produções',
      'Lotes e Validade',
    ])
  })

  it('keeps the new order to the admin and the stockist; the cook of the app reads the orders only (Production 23 §6)', async () => {
    const session = (role: 'cook' | 'stockist') =>
      vi.spyOn(authService, 'refresh').mockResolvedValue({
        access_token: 'a',
        token_type: 'bearer',
        user: { id: '3fa85f64-5717-4562-b3fc-2c963f66afa6', name: 'Ana Souza', email: 'ana@ristoapp.com.br' },
        company: { id: '7d9b6264-b522-4ef8-a28a-8141443f8c85', trade_name: 'Matriz', role, is_owner: false },
      })
    session('cook')
    await router.push('/producao/nova')
    expect(router.currentRoute.value.name).not.toBe(NEW_PRODUCTION_ROUTE_NAME)

    await router.push('/producao')
    expect(router.currentRoute.value.name).toBe(PRODUCTION_OVERVIEW_ROUTE_NAME)

    useAuthStore().setSession({
      access_token: 'a',
      token_type: 'bearer',
      user: { id: '3fa85f64-5717-4562-b3fc-2c963f66afa6', name: 'Ana Souza', email: 'ana@ristoapp.com.br' },
      company: { id: '7d9b6264-b522-4ef8-a28a-8141443f8c85', trade_name: 'Matriz', role: 'stockist', is_owner: false },
    })
    await router.push('/producao/nova')
    expect(router.currentRoute.value.name).toBe(NEW_PRODUCTION_ROUTE_NAME)
  })

  it('sends the QR link to the lot, keeping the portion and the quantity', async () => {
    // case 16
    vi.spyOn(authService, 'refresh').mockResolvedValue({
      access_token: 'a',
      token_type: 'bearer',
      user: { id: '3fa85f64-5717-4562-b3fc-2c963f66afa6', name: 'Ana Souza', email: 'ana@ristoapp.com.br' },
      company: { id: '7d9b6264-b522-4ef8-a28a-8141443f8c85', trade_name: 'Matriz', role: 'cook', is_owner: false },
    })
    await router.push(`/l/${LOT_ID}?p=2&q=2L`)

    expect(router.currentRoute.value.name).toBe(LOT_ROUTE_NAME)
    expect(router.currentRoute.value.params.lotId).toBe(LOT_ID)
    expect(router.currentRoute.value.query).toEqual({ p: '2', q: '2L' })
  })

  it('asks for the login first and comes back to the lot', async () => {
    // case 16
    vi.spyOn(authService, 'refresh').mockRejectedValue(sessionInvalid())
    await router.push(`/l/${LOT_ID}?p=2&q=2L`)

    expect(router.currentRoute.value.name).toBe('login')
    expect(router.currentRoute.value.query.redirect).toBe(`/producao/lotes/${LOT_ID}?p=2&q=2L`)
  })
})
