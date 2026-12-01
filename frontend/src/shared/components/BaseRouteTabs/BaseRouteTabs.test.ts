import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'
import { createMemoryHistory, createRouter } from 'vue-router'

import BaseRouteTabs, { type RouteTab } from './BaseRouteTabs.vue'

const empty = { render: () => null }
const router = createRouter({
  history: createMemoryHistory(),
  routes: [
    { path: '/perfil', name: 'perfil', component: empty },
    { path: '/senha', name: 'senha', component: empty },
    { path: '/sessoes', name: 'sessoes', component: empty },
  ],
})

const THREE_TABS: RouteTab[] = [
  { label: 'Meu Perfil', to: { name: 'perfil' }, active: false },
  { label: 'Senha e Segurança', to: { name: 'senha' }, active: true },
  { label: 'Sessões Ativas', to: { name: 'sessoes' }, active: false },
]

function mountTabs(tabs: RouteTab[] = THREE_TABS) {
  return mount(BaseRouteTabs, { props: { tabs, label: 'Páginas de Minha Conta' }, global: { plugins: [router] } })
}

describe('BaseRouteTabs', () => {
  it('marks only the active tab as the current page', () => {
    // UI 17 case 4
    const wrapper = mountTabs()

    const links = wrapper.findAll('a')
    expect(links.map((link) => link.text())).toEqual(['Meu Perfil', 'Senha e Segurança', 'Sessões Ativas'])
    expect(links.map((link) => link.attributes('href'))).toEqual(['/perfil', '/senha', '/sessoes'])
    expect(links.map((link) => link.attributes('aria-current'))).toEqual([undefined, 'page', undefined])
  })
  it.each([[[]], [THREE_TABS.slice(0, 1)]])('renders nothing with one tab or none (%#)', (tabs) => {
    // UI 17 case 5
    const wrapper = mountTabs(tabs)

    expect(wrapper.find('nav').exists()).toBe(false)
    expect(wrapper.find('a').exists()).toBe(false)
  })

  it('uses the label as the aria-label of the nav', () => {
    // UI 17 case 6
    expect(mountTabs().get('nav').attributes('aria-label')).toBe('Páginas de Minha Conta')
  })
})
