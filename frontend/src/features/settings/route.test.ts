import { describe, expect, it } from 'vitest'
import { createMemoryHistory, createRouter, type RouteRecordRaw } from 'vue-router'

import { routes } from '@/router'

import { createSettingsRoutes } from './route'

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
