// Mounts a page of Minha Conta as the app does: router, vue-query, Pinia with a session and
// the tooltip provider of the layout (Auth 23 tests)
import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { defineComponent, h, type Component } from 'vue'
import { createMemoryHistory, createRouter } from 'vue-router'

import { BaseTooltipProvider } from '@/shared/components'

import { useAuthStore } from '../store'
import type { MyAccount, Role } from '../types'

export const ACCOUNT: MyAccount = {
  id: '3fa85f64-5717-4562-b3fc-2c963f66afa6',
  name: 'Carlos André Silveira',
  email: 'carlos@ristoapp.com.br',
  phone: '11987654321',
  role: 'admin',
  joined_at: new Date(2023, 0, 10, 12, 0).toISOString(),
  company: { id: '7d9b6264-b522-4ef8-a28a-8141443f8c85', display_name: 'La Piazza' },
  terms: { version: '2026-09', accepted_at: new Date(2026, 8, 15, 14, 2).toISOString() },
}

export function sessionOf(role: Role, name = ACCOUNT.name) {
  return {
    access_token: 'access-1',
    token_type: 'bearer' as const,
    user: { id: ACCOUNT.id, name, email: ACCOUNT.email },
    company: { id: ACCOUNT.company.id, trade_name: 'La Piazza', role },
  }
}

let mounted: VueWrapper | undefined

export async function mountAccountPage(page: Component, role: Role = 'admin') {
  const pinia = createPinia()
  setActivePinia(pinia)
  const auth = useAuthStore()
  auth.setSession(sessionOf(role))
  const router = createRouter({ history: createMemoryHistory(), routes: [{ path: '/', component: { render: () => null } }] })
  await router.push('/')
  const queryClient = new QueryClient({ defaultOptions: { queries: { retry: false } } })
  mounted = mount(defineComponent(() => () => h(BaseTooltipProvider, null, () => h(page))), {
    attachTo: document.body,
    global: { plugins: [pinia, router, [VueQueryPlugin, { queryClient }]] },
  })
  await flushPromises()
  return { wrapper: mounted, auth, queryClient }
}

export function unmountAccountPage(): void {
  mounted?.unmount()
  mounted = undefined
  document.body.innerHTML = ''
}
