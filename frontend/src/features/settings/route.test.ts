import { createPinia, setActivePinia } from 'pinia'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { createMemoryHistory, createRouter, type RouteRecordRaw } from 'vue-router'

import { installAuthGuard } from '@/features/auth/route'
import { authService } from '@/features/auth/service'
import type { AuthResponse, Role } from '@/features/auth/types'
import { createAppRouter, routes } from '@/router'

import { createSettingsRoutes } from './route'

// Where the router goes, not what it renders (as the team route tests)
vi.mock('@/shared/layout/MainLayout/MainLayout.vue', () => ({ default: { render: () => null } }))
vi.mock('./views/NotificationCenterView.vue', () => ({ default: { render: () => null } }))
vi.mock('@/features/auth/views/ForbiddenView.vue', () => ({ default: { render: () => null } }))

afterEach(() => {
  vi.restoreAllMocks()
})

const page = { render: () => null }

describe('createSettingsRoutes', () => {
  it('opens the parent route to every role, without a redirect; pages keep their roles', () => {
    // NAV-03 case 1
    const pages: RouteRecordRaw[] = [
      {
        path: 'dispositivos',
        name: 'dispositivos',
        component: page,
        meta: { title: 'Dispositivos operacionais', roles: ['admin'], settingsGroup: 'restaurant', settingsOrder: 40 },
      },
    ]

    const [parent] = createSettingsRoutes(pages)

    expect(parent!.path).toBe('configuracoes')
    expect(parent!.meta?.roles).toBeUndefined()
    expect(parent!.redirect).toBeUndefined()
    const child = parent!.children!.find((route) => route.path === 'dispositivos')
    expect(child?.meta?.roles).toEqual(['admin'])
  })

  it('stamps the group label on each page for the breadcrumb', () => {
    // NAV-03 §5
    const [parent] = createSettingsRoutes([
      { path: 'perfil', name: 'perfil', component: page, meta: { title: 'Meu Perfil', settingsGroup: 'account', settingsOrder: 10 } },
    ])

    expect(parent!.children!.find((route) => route.path === 'perfil')?.meta?.breadcrumbGroup).toBe('Minha Conta')
  })

  it('has the home page as the index route named "configuracoes"', () => {
    // NAV-03 §3: the index route is the home page (Settings 04 gives it the view)
    const [parent] = createSettingsRoutes([])

    expect(parent!.children![0]).toMatchObject({ path: '', name: 'configuracoes' })
  })
})

describe('pages of Settings 05', () => {
  const router = createRouter({ history: createMemoryHistory(), routes })
  const roles = (name: string) => router.resolve({ name }).matched.flatMap((record) => record.meta.roles ?? [])

  it('opens Dados da Empresa and Parâmetros only to the admin', () => {
    // Settings 05 case 12: the auth guard reads the roles (stockist and cook get "Acesso negado")
    expect(router.resolve({ name: 'dados-empresa' }).path).toBe('/configuracoes/empresa')
    expect(router.resolve({ name: 'parametros-operacionais' }).path).toBe('/configuracoes/parametros')
    expect(roles('dados-empresa')).toEqual(['admin'])
    expect(roles('parametros-operacionais')).toEqual(['admin'])
  })

  it('opens Aparência and Impressora e dispositivo to every role, in their groups', () => {
    // Settings 05 §3
    expect(roles('aparencia')).toEqual([])
    expect(roles('impressora-dispositivo')).toEqual([])
    expect(router.resolve({ name: 'aparencia' }).meta.settingsGroup).toBe('preferences')
    expect(router.resolve({ name: 'impressora-dispositivo' }).meta.settingsGroup).toBe('station')
  })
})

describe('pages of Settings 06', () => {
  const router = createRouter({ history: createMemoryHistory(), routes })
  const roles = (name: string) => router.resolve({ name }).matched.flatMap((record) => record.meta.roles ?? [])

  function session(role: Role): AuthResponse {
    return {
      access_token: 'access-1',
      token_type: 'bearer',
      user: { id: '3fa85f64-5717-4562-b3fc-2c963f66afa6', name: 'Carlos André', email: 'carlos@ristoapp.com.br' },
      company: { id: '7d9b6264-b522-4ef8-a28a-8141443f8c85', trade_name: 'La Piazza', role },
    }
  }

  it('puts the preferences in Preferências and the center outside Configurações, for admin and stockist', () => {
    // Settings 06 §3
    expect(router.resolve({ name: 'preferencias-notificacao' }).path).toBe('/configuracoes/notificacoes')
    expect(router.resolve({ name: 'preferencias-notificacao' }).meta).toMatchObject({ settingsGroup: 'preferences', settingsOrder: 2 })
    expect(roles('preferencias-notificacao')).toEqual(['admin', 'stockist'])
    expect(router.resolve({ name: 'notificacoes' }).path).toBe('/notificacoes')
    expect(router.resolve({ name: 'notificacoes' }).meta.nav).toBeUndefined()
    expect(roles('notificacoes')).toEqual(['admin', 'stockist'])
  })

  it('shows "Acesso negado" to the cook on the center', async () => {
    // Settings 06 case 11
    setActivePinia(createPinia())
    vi.spyOn(authService, 'refresh').mockResolvedValue(session('cook'))
    const app = createAppRouter(createMemoryHistory(), { reload: vi.fn() })
    installAuthGuard(app)

    await app.push('/notificacoes')

    expect(app.currentRoute.value.name).toBe('forbidden')
  })

  it('opens the center to the stockist', async () => {
    setActivePinia(createPinia())
    vi.spyOn(authService, 'refresh').mockResolvedValue(session('stockist'))
    const app = createAppRouter(createMemoryHistory(), { reload: vi.fn() })
    installAuthGuard(app)

    await app.push('/notificacoes')

    expect(app.currentRoute.value.name).toBe('notificacoes')
  })
})
