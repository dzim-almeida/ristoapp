import { mount, flushPromises } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { describe, expect, it } from 'vitest'
import { createMemoryHistory, createRouter } from 'vue-router'

import { useAuthStore } from '@/features/auth/store'
import type { Role } from '@/features/auth/types'

import DashboardForbidden from './DashboardForbidden.vue'

function setup(role: Role) {
  setActivePinia(createPinia())
  useAuthStore().setSession({
    access_token: 't',
    token_type: 'bearer',
    user: { id: '99999999-9999-4999-8999-999999999999', name: 'Rafael Souza', email: 'rafael@ristoapp.com.br' },
    company: { id: '7d9b6264-b522-4ef8-a28a-8141443f8c85', trade_name: 'Matriz', role },
  })
  const router = createRouter({
    history: createMemoryHistory(),
    routes: [
      { path: '/', name: 'painel', component: { render: () => null } },
      { path: '/estoque', name: 'estoque', component: { render: () => null } },
      { path: '/producao', name: 'producao', component: { render: () => null } },
    ],
  })
  return { router }
}

describe('DashboardForbidden', () => {
  it('shows the texts of the frame S6, with no error code', () => {
    // Dashboard 07 §12, case 14
    const { router } = setup('stockist')
    const wrapper = mount(DashboardForbidden, { global: { plugins: [router] } })

    expect(wrapper.find('h1').text()).toBe('Você não tem acesso ao painel')
    expect(wrapper.text()).toContain('exclusivo para administradores')
    expect(wrapper.text()).not.toContain('FORBIDDEN_ROLE')
  })

  it('the stockist goes to Estoque, the cook to Produções', async () => {
    for (const [role, label, name] of [
      ['stockist', 'Ir para Estoque', 'estoque'],
      ['cook', 'Ir para Produções', 'producao'],
    ] as const) {
      const { router } = setup(role)
      const wrapper = mount(DashboardForbidden, { global: { plugins: [router] } })
      await router.isReady()

      expect(wrapper.text()).toContain(label)
      await wrapper.find('button').trigger('click')
      await flushPromises()
      expect(router.currentRoute.value.name).toBe(name)
    }
  })
})
