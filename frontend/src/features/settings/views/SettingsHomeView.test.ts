import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { computed } from 'vue'
import { createMemoryHistory, createRouter, type RouteRecordRaw } from 'vue-router'

import type { Role } from '@/features/auth/types'
import { CURRENT_USER, toCurrentUser } from '@/shared/layout/MainLayout/useCurrentUser'

import { settingsService } from '../service'
import SettingsHomeView from './SettingsHomeView.vue'

const page = { render: () => null }
const route = (name: string, roles?: Role[], path = name): RouteRecordRaw => ({
  path: `/configuracoes/${path}`,
  name,
  component: page,
  meta: { roles },
})

// The pages the cards open, with the roles of the real routes (NAV-03, Settings 05 and 06)
const ROUTES: RouteRecordRaw[] = [
  { path: '/', component: page },
  route('meu-perfil', undefined, 'perfil'),
  route('senha-seguranca'),
  route('sessoes-ativas'),
  route('termos-privacidade'),
  route('meu-pin', ['cook']),
  route('aparencia'),
  route('preferencias-notificacao', ['admin', 'stockist']),
  route('impressora-dispositivo'),
  route('dados-empresa', ['admin']),
  route('parametros-operacionais', ['admin']),
  route('equipe', ['admin']),
  route('dispositivos', ['admin']),
]

let wrapper: VueWrapper | undefined

async function mountHome(role: Role) {
  const router = createRouter({ history: createMemoryHistory(), routes: ROUTES })
  await router.push('/')
  const user = toCurrentUser({ name: 'Carlos André', email: 'carlos@ristoapp.com.br' }, role, 'La Piazza')
  wrapper = mount(SettingsHomeView, {
    attachTo: document.body,
    global: {
      plugins: [router, [VueQueryPlugin, { queryClient: new QueryClient({ defaultOptions: { queries: { retry: false } } }) }]],
      provide: { [CURRENT_USER as symbol]: computed(() => user) },
    },
  })
  await flushPromises()
  return router
}

const groups = () => [...document.querySelectorAll('section')].map((section) => section.querySelector('h2')!.textContent!.replace('Admin', '').trim())
const cardTitles = () => [...document.querySelectorAll('section a')].map((card) => card.querySelector('span span')!.textContent!.trim())

beforeEach(() => {
  vi.spyOn(settingsService, 'getHomeAccount').mockResolvedValue({
    name: 'Carlos André Silveira',
    email: 'carlos@ristoapp.com.br',
    role: 'admin',
    company: { display_name: 'La Piazza' },
    terms: { version: '2026-09', accepted_at: '2026-09-15T17:00:00Z' },
  })
  vi.spyOn(settingsService, 'listHomeSessions').mockResolvedValue([{ id: 'a' }])
  vi.spyOn(settingsService, 'getNotificationPreferences').mockResolvedValue([])
  vi.spyOn(settingsService, 'getCompany').mockRejectedValue(new Error('Network Error'))
  vi.spyOn(settingsService, 'getParameters').mockRejectedValue(new Error('Network Error'))
  vi.spyOn(settingsService, 'getTeamSummary').mockResolvedValue({ total: 4 })
  vi.spyOn(settingsService, 'listDevices').mockResolvedValue([])
})

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
  document.body.innerHTML = ''
  vi.restoreAllMocks()
})

describe('SettingsHomeView', () => {
  it('shows the four groups and the cards of the admin, without Meu PIN', async () => {
    // case 1
    await mountHome('admin')

    expect(groups()).toEqual(['Minha Conta', 'Preferências', 'Estação de Trabalho', 'Restaurante'])
    expect(cardTitles()).toEqual([
      'Senha e Segurança',
      'Sessões Ativas',
      'Termos e Privacidade',
      'Aparência',
      'Notificações',
      'Impressora e dispositivo',
      'Dados da Empresa',
      'Parâmetros Operacionais',
      'Equipe',
      'Dispositivos operacionais',
    ])
    expect(document.querySelector('section:last-of-type h2')?.textContent).toContain('Admin')
  })

  it('shows Notificações to the stockist, without Restaurante', async () => {
    // case 2
    await mountHome('stockist')

    expect(groups()).toEqual(['Minha Conta', 'Preferências', 'Estação de Trabalho'])
    expect(cardTitles()).toContain('Notificações')
    expect(settingsService.getTeamSummary).not.toHaveBeenCalled()
  })

  it('shows Meu PIN to the cook, without Notificações and without Restaurante', async () => {
    // case 3
    await mountHome('cook')

    expect(groups()).toEqual(['Minha Conta', 'Preferências', 'Estação de Trabalho'])
    expect(cardTitles()).toContain('Meu PIN')
    expect(cardTitles()).not.toContain('Notificações')
  })

  it('keeps a card whose read failed, without a status and without an error on the page', async () => {
    // case 9 (Settings 04 §4)
    await mountHome('admin')

    const company = [...document.querySelectorAll('section a')].find((card) => card.textContent?.includes('Dados da Empresa'))!
    expect(company.querySelector('[data-part="status"]')).toBeNull()
    expect(document.querySelector('[role="alert"]')).toBeNull()
  })

  it.each(['card', 'button'])('opens Meu Perfil from the summary %s', async (target) => {
    // case 10
    const router = await mountHome('admin')
    const summary = document.querySelector<HTMLElement>('[data-part="account-summary"]')!
    expect(summary.textContent).toContain('Carlos André Silveira')
    expect(summary.textContent).toContain('La Piazza · carlos@ristoapp.com.br')
    expect(summary.textContent).toContain('Administrador')

    ;(target === 'card' ? summary : summary.querySelector('button')!).click()
    await flushPromises()

    expect(router.currentRoute.value.path).toBe('/configuracoes/perfil')
  })

  it('falls back to the session and hides the e-mail when /auth/me fails', async () => {
    // Settings 04 §4
    vi.mocked(settingsService.getHomeAccount).mockRejectedValue(new Error('Network Error'))
    await mountHome('stockist')

    const summary = document.querySelector('[data-part="account-summary"]')!
    expect(summary.textContent).toContain('Carlos André')
    expect(summary.textContent).toContain('Estoquista')
    expect(summary.textContent).not.toContain('carlos@ristoapp.com.br')
  })
})
