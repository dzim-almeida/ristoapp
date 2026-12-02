// Mounts a settings page as the app does: router, vue-query, Pinia with a session and the
// tooltip provider of the layout (Settings 05 tests)
import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { AxiosError, AxiosHeaders, type AxiosResponse } from 'axios'
import { createPinia, setActivePinia } from 'pinia'
import { computed, defineComponent, h, type Component } from 'vue'
import { createMemoryHistory, createRouter } from 'vue-router'

import { useAuthStore } from '@/features/auth/store'
import { BaseTooltipProvider } from '@/shared/components'
import { CURRENT_USER, toCurrentUser } from '@/shared/layout/MainLayout/useCurrentUser'

let mounted: VueWrapper | undefined

/** path: where the page opens; role: the session role the layout sees (the bell summary, Settings 06). */
export async function mountSettingsPage(page: Component, { path = '/', role = 'admin' }: { path?: string; role?: string } = {}) {
  const pinia = createPinia()
  setActivePinia(pinia)
  useAuthStore().setSession({
    access_token: 'access-1',
    token_type: 'bearer',
    user: { id: '3fa85f64-5717-4562-b3fc-2c963f66afa6', name: 'Carlos André', email: 'carlos@ristoapp.com.br' },
    company: { id: '7d9b6264-b522-4ef8-a28a-8141443f8c85', trade_name: 'La Piazza', role: 'admin' },
  })
  const empty = { render: () => null }
  const router = createRouter({
    history: createMemoryHistory(),
    routes: [
      { path: '/', component: empty },
      { path: '/dispositivo/parear', component: empty },
      { path: '/notificacoes', name: 'notificacoes', component: empty },
      { path: '/configuracoes/notificacoes', name: 'preferencias-notificacao', component: empty },
    ],
  })
  await router.push(path)
  const queryClient = new QueryClient({ defaultOptions: { queries: { retry: false } } })
  mounted = mount(defineComponent(() => () => h(BaseTooltipProvider, null, () => h(page))), {
    attachTo: document.body,
    global: {
      plugins: [pinia, router, [VueQueryPlugin, { queryClient }]],
      provide: { [CURRENT_USER as symbol]: computed(() => toCurrentUser({ name: 'Carlos André', email: 'carlos@ristoapp.com.br' }, role, 'La Piazza')) },
    },
  })
  await flushPromises()
  return { wrapper: mounted, router, queryClient }
}

export function unmountSettingsPage(): void {
  mounted?.unmount()
  mounted = undefined
  document.body.innerHTML = ''
}

export function apiError(status: number, code: string, message: string, details: { field: string; message: string }[] = [], field: string | null = null) {
  const config = { headers: new AxiosHeaders() }
  const data = { success: false, error: { code, message, field, details } }
  const response = { status, data, statusText: '', headers: {}, config } as AxiosResponse
  return new AxiosError('Request failed', 'ERR_BAD_REQUEST', config, {}, response)
}

export const input = (name: string) => document.querySelector<HTMLInputElement | HTMLTextAreaElement>(`[name="${name}"]`)!
export const errors = () => [...document.querySelectorAll('[data-part="error"]')].map((e) => e.textContent?.trim())
export const button = (text: string) => [...document.querySelectorAll<HTMLButtonElement>('button')].find((b) => b.textContent?.trim() === text)

export async function type(name: string, value: string) {
  const element = input(name)
  element.value = value
  element.dispatchEvent(new Event('input'))
  await flushPromises()
}

export async function submit(name: string) {
  input(name).closest('form')!.dispatchEvent(new Event('submit'))
  await flushPromises()
}
