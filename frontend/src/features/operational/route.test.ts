import { flushPromises, mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'
import { createMemoryHistory, createRouter } from 'vue-router'

import { createSettingsRoutes } from '@/features/settings/route'
import SettingsView from '@/features/settings/views/SettingsView.vue'
import { routes } from '@/router'

import { DEVICES_ROUTE_NAME } from './constants'

describe('operational settings routes', () => {
  it('puts the devices under Configurações, for admins only', () => {
    // Operational 06 §9: only admin opens it (the auth guard reads the parent roles)
    const router = createRouter({ history: createMemoryHistory(), routes })
    const resolved = router.resolve({ name: DEVICES_ROUTE_NAME })

    expect(resolved.path).toBe('/configuracoes/dispositivos')
    expect(resolved.matched.flatMap((record) => record.meta.roles ?? [])).toEqual(['admin'])
    expect(resolved.meta.title).toBe('Dispositivos operacionais')
  })

  it('shows a tab per settings page, the current one marked', async () => {
    // Fictitious pages shaped as the real ones: the team has its index as the empty child
    const page = { render: () => null }
    const pages = [
      { path: 'equipe', meta: { title: 'Equipe' }, children: [{ path: '', name: 'equipe', component: page }, { path: 'novo', name: 'equipe-novo', component: page }] },
      { path: 'dispositivos', name: DEVICES_ROUTE_NAME, component: page, meta: { title: 'Dispositivos operacionais' } },
    ]
    const router = createRouter({ history: createMemoryHistory(), routes: [{ path: '/', children: createSettingsRoutes(pages) }] })
    await router.push('/configuracoes/equipe/novo')
    const wrapper = mount(SettingsView, { global: { plugins: [router], stubs: { RouterView: true } } })
    await flushPromises()

    const tabs = wrapper.findAll('nav a')
    expect(tabs.map((tab) => tab.text())).toEqual(['Equipe', 'Dispositivos operacionais'])
    expect(tabs.map((tab) => tab.attributes('aria-current'))).toEqual(['page', undefined])
  })
})
