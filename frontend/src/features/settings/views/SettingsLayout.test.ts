import { flushPromises, mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'
import { computed } from 'vue'
import { createMemoryHistory, createRouter, type RouteRecordRaw } from 'vue-router'

import { CURRENT_USER, type CurrentUser } from '@/shared/layout/MainLayout/useCurrentUser'

import { createSettingsRoutes } from '../route'
import SettingsLayout from './SettingsLayout.vue'

const page = { render: () => null }

// Fictitious pages shaped as the real ones: the team has its index as the empty child
const pages: RouteRecordRaw[] = [
  { path: 'perfil', name: 'perfil', component: page, meta: { title: 'Meu Perfil', settingsGroup: 'account', settingsOrder: 10 } },
  { path: 'senha', name: 'senha', component: page, meta: { title: 'Senha e Segurança', settingsGroup: 'account', settingsOrder: 20 } },
  {
    path: 'meu-pin',
    name: 'meu-pin',
    component: page,
    meta: { title: 'Meu PIN', roles: ['cook'], settingsGroup: 'account', settingsOrder: 50 },
  },
  {
    path: 'empresa',
    name: 'empresa',
    component: page,
    meta: { title: 'Dados da Empresa', roles: ['admin'], settingsGroup: 'restaurant', settingsOrder: 10 },
  },
  {
    path: 'parametros',
    name: 'parametros',
    component: page,
    meta: { title: 'Parâmetros Operacionais', roles: ['admin'], settingsGroup: 'restaurant', settingsOrder: 20 },
  },
  {
    path: 'equipe',
    meta: {
      title: 'Equipe',
      description: 'Gerenciamento de membros, acessos e cargos da unidade atual.',
      roles: ['admin'],
      settingsGroup: 'restaurant',
      settingsOrder: 30,
      settingsTabs: false,
    },
    children: [
      { path: '', name: 'equipe', component: page },
      { path: 'novo', name: 'equipe-novo', component: page, meta: { title: 'Novo Membro' } },
    ],
  },
  {
    path: 'dispositivos',
    name: 'dispositivos',
    component: page,
    meta: {
      title: 'Dispositivos operacionais',
      description: 'Aparelhos compartilhados da cozinha.',
      roles: ['admin'],
      settingsGroup: 'restaurant',
      settingsOrder: 40,
    },
  },
]

async function mountLayout(path: string, accessRole: string) {
  const router = createRouter({ history: createMemoryHistory(), routes: [{ path: '/', children: createSettingsRoutes(pages) }] })
  await router.push(path)
  const user: CurrentUser = { name: 'Ana', email: 'ana@ristoapp.com.br', role: null, accessRole, companyName: 'La Piazza' }
  const wrapper = mount(SettingsLayout, {
    global: { plugins: [router], provide: { [CURRENT_USER as symbol]: computed(() => user) }, stubs: { RouterView: true } },
  })
  await flushPromises()
  return wrapper
}

function tabs(wrapper: Awaited<ReturnType<typeof mountLayout>>) {
  return wrapper.findAll('nav[aria-label="Páginas de Restaurante"] a, nav[aria-label="Páginas de Minha Conta"] a')
}

describe('SettingsLayout', () => {
  it('shows the tabs of the group visible to the admin, the current one marked', async () => {
    // NAV-03 case 2
    const wrapper = await mountLayout('/configuracoes/dispositivos', 'admin')

    expect(tabs(wrapper).map((tab) => tab.text())).toEqual([
      'Dados da Empresa',
      'Parâmetros Operacionais',
      'Equipe',
      'Dispositivos operacionais',
    ])
    expect(tabs(wrapper).map((tab) => tab.attributes('aria-current'))).toEqual([undefined, undefined, undefined, 'page'])
    expect(tabs(wrapper)[2]!.attributes('href')).toBe('/configuracoes/equipe')
  })

  it('shows no tabs on the team page', async () => {
    // NAV-03 case 2 (decision 3)
    const wrapper = await mountLayout('/configuracoes/equipe', 'admin')

    expect(wrapper.find('nav').exists()).toBe(false)
    expect(wrapper.get('h1').text()).toBe('Equipe')
  })

  it.each([
    ['cook', ['Meu Perfil', 'Senha e Segurança', 'Meu PIN']],
    ['admin', ['Meu Perfil', 'Senha e Segurança']],
    ['stockist', ['Meu Perfil', 'Senha e Segurança']],
  ])('shows Meu PIN among the Minha Conta tabs only to the cook (%s)', async (role, expected) => {
    // NAV-03 case 3
    const wrapper = await mountLayout('/configuracoes/perfil', role)

    expect(tabs(wrapper).map((tab) => tab.text())).toEqual(expected)
  })

  it('shows the way back, the group, the title and the description of the page', async () => {
    // NAV-03 §4 and case 9
    const wrapper = await mountLayout('/configuracoes/dispositivos', 'admin')

    const back = wrapper.get('a[data-part="back"]')
    expect(back.text()).toBe('Configurações')
    expect(back.attributes('href')).toBe('/configuracoes')
    expect(wrapper.get('[data-part="group"]').text()).toBe('Restaurante')
    expect(wrapper.get('h1').text()).toBe('Dispositivos operacionais')
    expect(wrapper.text()).toContain('Aparelhos compartilhados da cozinha.')
  })

  it('has a place for the actions of the page next to the title', async () => {
    // NAV-03 revision 2
    const wrapper = await mountLayout('/configuracoes/equipe', 'admin')

    expect(wrapper.find('[data-part="actions"]').exists()).toBe(true)
  })

  it.each(['/configuracoes', '/configuracoes/equipe/novo'])('only renders the page at %s', async (path) => {
    // NAV-03 §4: the home page, and a page below a group page with a header of its own
    const wrapper = await mountLayout(path, 'admin')

    expect(wrapper.find('h1').exists()).toBe(false)
    expect(wrapper.find('nav').exists()).toBe(false)
    expect(wrapper.find('a[data-part="back"]').exists()).toBe(false)
    expect(wrapper.find('router-view-stub').exists()).toBe(true)
  })
})
