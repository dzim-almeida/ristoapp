import { AxiosError, AxiosHeaders, type AxiosResponse } from 'axios'
import { createPinia, setActivePinia } from 'pinia'
import { describe, expect, it, vi } from 'vitest'

import { installAuthGuard } from './features/auth/route'
import { authService } from './features/auth/service'
import router from './router'

describe('router', () => {
  it('sends unknown paths home, where the guard asks for the login', async () => {
    setActivePinia(createPinia())
    const config = { headers: new AxiosHeaders() }
    const data = { success: false, error: { code: 'SESSION_INVALID', message: 'x', field: null, details: [] } }
    const response = { status: 401, data, statusText: '', headers: {}, config } as AxiosResponse
    vi.spyOn(authService, 'refresh').mockRejectedValue(new AxiosError('x', 'ERR_BAD_REQUEST', config, {}, response))
    installAuthGuard(router)

    await router.push('/pagina-que-nao-existe')

    expect(router.currentRoute.value.name).toBe('login')
    expect(router.currentRoute.value.query).toEqual({})
    expect(router.getRoutes().map((route) => route.name)).toEqual(
      expect.arrayContaining(['login', 'register', 'forbidden', 'home']),
    )
  })
})
