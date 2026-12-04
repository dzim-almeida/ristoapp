import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount } from '@vue/test-utils'
import { AxiosError, AxiosHeaders, type AxiosResponse } from 'axios'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { createMemoryHistory, createRouter, type Router } from 'vue-router'

import App from './App.vue'
import { installAuthGuard } from './features/auth/route'
import { authService } from './features/auth/service'
import type { AuthResponse } from './features/auth/types'
import { tabTitle } from './router'
import { requestLabelReading } from './shared/composables/useLabelReading'
import { isStockAdjustmentAvailable } from './shared/composables/useStockAdjustment'

const page = (text: string) => ({ template: `<p data-part="page">${text}</p>` })

function authResponse(): AuthResponse {
  return {
    access_token: 'access-1',
    token_type: 'bearer',
    user: { id: '3fa85f64-5717-4562-b3fc-2c963f66afa6', name: 'Carlos', email: 'c@ristoapp.com' },
    company: { id: '7d9b6264-b522-4ef8-a28a-8141443f8c85', trade_name: 'Matriz', role: 'admin' },
  }
}

function sessionInvalid(): AxiosError {
  const config = { headers: new AxiosHeaders() }
  const data = { success: false, error: { code: 'SESSION_INVALID', message: 'x', field: null, details: [] } }
  const response = { status: 401, data, statusText: '', headers: {}, config } as AxiosResponse
  return new AxiosError('Request failed', 'ERR_BAD_REQUEST', config, {}, response)
}

const networkError = () => new AxiosError('Network Error', 'ERR_NETWORK')

let router: Router
const mounted: { unmount: () => void }[] = []

beforeEach(() => {
  const pinia = createPinia()
  setActivePinia(pinia)
  router = createRouter({
    history: createMemoryHistory(),
    routes: [
      { path: '/', name: 'painel', component: page('Início') },
      { path: '/login', name: 'login', component: page('Login'), meta: { guestOnly: true, title: 'Entrar' } },
      { path: '/estoque', name: 'stock', component: page('Estoque'), meta: { title: 'Estoque' } },
      { path: '/dispositivo/parear', name: 'device-pair', component: page('Parear'), meta: { device: true, public: true } },
    ],
  })
  installAuthGuard(router)
  // The app router sets the tab title (router.ts); App.vue announces it
  router.afterEach((to) => {
    document.title = tabTitle(to.meta.title)
  })
})

afterEach(() => {
  mounted.splice(0).forEach((wrapper) => wrapper.unmount())
  vi.restoreAllMocks()
})

async function openApp(path: string) {
  const wrapper = mount(App, { global: { plugins: [router, [VueQueryPlugin, { queryClient: new QueryClient() }]] } })
  mounted.push(wrapper)
  await router.push(path).catch(() => {})
  await flushPromises()
  return wrapper
}

describe('App', () => {
  it('shows the splash while the session is unknown', async () => {
    vi.spyOn(authService, 'refresh').mockReturnValue(new Promise(() => {}))
    const wrapper = mount(App, { global: { plugins: [router, [VueQueryPlugin, { queryClient: new QueryClient() }]] } })
    mounted.push(wrapper)

    void router.push('/estoque') // never settles: the refresh does not answer
    await flushPromises()

    expect(wrapper.find('[data-part="page"]').exists()).toBe(false)
    expect(wrapper.text()).not.toContain('Sem conexão')
  })

  it('shows the route once the session is restored', async () => {
    vi.spyOn(authService, 'refresh').mockResolvedValue(authResponse())

    const wrapper = await openApp('/estoque')

    expect(wrapper.get('[data-part="page"]').text()).toBe('Estoque')
  })

  it('shows a device route without the session splash nor a refresh', async () => {
    // Operational decision 34: the device never checks a user session
    const refresh = vi.spyOn(authService, 'refresh').mockReturnValue(new Promise(() => {}))

    const wrapper = await openApp('/dispositivo/parear')

    expect(wrapper.get('[data-part="page"]').text()).toBe('Parear')
    expect(refresh).not.toHaveBeenCalled()
  })

  it('mounts the movements panel that other screens open in place, only with a session', async () => {
    // Stock-Count 14 §6.3: the host of the bridge of shared/composables
    vi.spyOn(authService, 'refresh').mockResolvedValue(authResponse())
    expect(isStockAdjustmentAvailable()).toBe(false)

    await openApp('/estoque')
    expect(isStockAdjustmentAvailable()).toBe(true)

    mounted.splice(0).forEach((wrapper) => wrapper.unmount())
    expect(isStockAdjustmentAvailable()).toBe(false)
  })

  it('opens the dialogs of the bridges outside the layout, with their tooltips', async () => {
    // Production 21 Revisão 5: the hosts sit outside the MainLayout, and the dialog's close
    // button has a tooltip; without a provider of their own the dialog never opened
    vi.spyOn(authService, 'refresh').mockResolvedValue(authResponse())
    const errors = vi.spyOn(console, 'warn').mockImplementation(() => {})
    await openApp('/estoque')

    void requestLabelReading()
    await flushPromises()

    expect(document.body.querySelector('[role="dialog"]')?.textContent).toContain('Ler etiqueta')
    expect(errors.mock.calls.some(([message]) => String(message).includes('Unhandled error'))).toBe(false)
  })

  it('announces the page title after each navigation', async () => {
    // case 27
    vi.spyOn(authService, 'refresh').mockRejectedValue(sessionInvalid())

    const wrapper = await openApp('/login')
    await vi.waitFor(() =>
      expect(wrapper.get('[aria-live="polite"]').text()).toBe('Entrar · RistoApp'),
    )
  })

  it('shows the offline notice and restores the session by itself when back online', async () => {
    const refresh = vi
      .spyOn(authService, 'refresh')
      .mockRejectedValueOnce(networkError())
      .mockResolvedValueOnce(authResponse())

    const wrapper = await openApp('/estoque')
    expect(wrapper.text()).toContain('Sem conexão com o servidor')

    window.dispatchEvent(new Event('online'))
    await flushPromises()

    expect(refresh).toHaveBeenCalledTimes(2)
    expect(router.currentRoute.value.name).toBe('stock')
    expect(wrapper.get('[data-part="page"]').text()).toBe('Estoque')
  })

  it('runs the guard again after a retry that finds no session', async () => {
    vi.spyOn(authService, 'refresh')
      .mockRejectedValueOnce(networkError())
      .mockRejectedValueOnce(sessionInvalid())

    const wrapper = await openApp('/estoque')
    await wrapper.get('button').trigger('click')
    await flushPromises()

    expect(router.currentRoute.value.name).toBe('login')
    expect(router.currentRoute.value.query).toEqual({ redirect: '/estoque' })
    expect(wrapper.get('[data-part="page"]').text()).toBe('Login')
  })

  it('keeps the notice, loading, while retrying', async () => {
    let answer: (value: AuthResponse) => void = () => {}
    vi.spyOn(authService, 'refresh')
      .mockRejectedValueOnce(networkError())
      .mockReturnValueOnce(new Promise((resolve) => (answer = resolve)))

    const wrapper = await openApp('/estoque')
    await wrapper.get('button').trigger('click')

    expect(wrapper.get('button').attributes('aria-busy')).toBe('true')

    answer(authResponse())
    await flushPromises()
    expect(wrapper.get('[data-part="page"]').text()).toBe('Estoque')
  })
})
