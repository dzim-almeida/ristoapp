import { ChefHat, LayoutGrid, Package } from '@lucide/vue'
import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { computed } from 'vue'
import { createMemoryHistory, createRouter, type RouteRecordRaw } from 'vue-router'

import { clearDeviceState, setDeviceState } from '@/shared/api/device'

import MainLayout from '../MainLayout/MainLayout.vue'
import { DEVICE_HOME_ROUTE_NAME, HOME_ROUTE_NAME } from '../MainLayout/navigation'
import { CURRENT_USER } from '../MainLayout/useCurrentUser'
import DeviceLayout from './DeviceLayout.vue'

const empty = { render: () => null }

const ROUTES: RouteRecordRaw[] = [
  {
    path: '/dispositivo',
    name: DEVICE_HOME_ROUTE_NAME,
    component: DeviceLayout,
    meta: { device: true, public: true },
    children: [
      { path: 'producoes', name: 'dispositivo-producoes', component: empty, meta: { device: true, public: true, title: 'Produções', nav: { icon: ChefHat, order: 10 } } },
      { path: 'fichas', name: 'dispositivo-fichas', component: empty, meta: { device: true, public: true, title: 'Fichas Técnicas', nav: { icon: Package, order: 20 } } },
    ],
  },
  {
    path: '/',
    component: MainLayout,
    children: [{ path: 'painel', name: HOME_ROUTE_NAME, component: empty, meta: { title: 'Painel', nav: { icon: LayoutGrid, order: 10 } } }],
  },
]

let wrapper: VueWrapper | undefined

async function mountAt(path: string) {
  const router = createRouter({ history: createMemoryHistory(), routes: ROUTES })
  await router.push(path)
  wrapper = mount({ template: '<RouterView />' }, {
    attachTo: document.body,
    global: { plugins: [router, [VueQueryPlugin, { queryClient: new QueryClient() }]], provide: { [CURRENT_USER as symbol]: computed(() => null) } },
  })
  await flushPromises()
  return wrapper
}

function navLabels(): string[] {
  return [...document.querySelectorAll('nav[aria-label="Principal"] a')].map((link) => link.textContent?.trim() ?? '')
}

beforeEach(() => {
  vi.stubGlobal('matchMedia', (query: string) => ({ matches: true, media: query, addEventListener: () => {}, removeEventListener: () => {} }))
})

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
  document.body.innerHTML = ''
  clearDeviceState()
  vi.unstubAllGlobals()
})

describe('DeviceLayout', () => {
  it('lists only the device routes with meta.nav', async () => {
    // UI 13 · case 1
    await mountAt('/dispositivo/producoes')
    expect(navLabels()).toEqual(['Produções', 'Fichas Técnicas'])
  })

  it('shows the device name in the card', async () => {
    // UI 13 · case 2
    setDeviceState({ id: 'd1', name: 'Bancada quente', status: 'active' })
    await mountAt('/dispositivo/producoes')
    expect(document.body.textContent).toContain('Dispositivo operacional')
    expect(document.body.textContent).toContain('Bancada quente')
  })

  it('keeps the card as a skeleton until the name loads', async () => {
    // UI 13 · case 3
    await mountAt('/dispositivo/producoes')
    expect(document.querySelector('.animate-pulse')).not.toBeNull()
  })

  it('has no person, avatar menu nor notifications', async () => {
    // UI 13 · case 4
    setDeviceState({ id: 'd1', name: 'Bancada quente', status: 'active' })
    await mountAt('/dispositivo/producoes')
    expect(document.querySelector('[aria-label*="Menu do usuário"], [aria-label*="menu do usuário"]')).toBeNull()
    expect(document.body.textContent).not.toContain('Notificações')
    expect(document.body.textContent).not.toContain('Sair')
  })

  it('keeps the device routes out of the app menu', async () => {
    // UI 13 §9: the MainLayout does not change
    await mountAt('/painel')
    expect(navLabels()).toEqual(['Painel'])
  })
})
