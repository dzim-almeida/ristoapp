import { describe, expect, it } from 'vitest'
import type { RouteRecordRaw } from 'vue-router'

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
