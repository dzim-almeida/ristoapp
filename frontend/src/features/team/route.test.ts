import { mount } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { computed, defineComponent } from 'vue'
import { createMemoryHistory, type Router } from 'vue-router'

import { installAuthGuard } from '@/features/auth/route'
import { authService } from '@/features/auth/service'
import type { AuthResponse, Role } from '@/features/auth/types'
import { createAppRouter } from '@/router'
import { CURRENT_USER } from '@/shared/layout/MainLayout/useCurrentUser'
import { useNavigation } from '@/shared/layout/MainLayout/useNavigation'

// The tests check where the router goes, not what it renders: compiling the real
// lazy views on the first navigation went past the 5 s timeout with the whole suite
vi.mock('@/shared/layout/MainLayout/MainLayout.vue', () => ({ default: { render: () => null } }))
vi.mock('./views/TeamView.vue', () => ({ default: { render: () => null } }))
vi.mock('./views/AddMemberView.vue', () => ({ default: { render: () => null } }))
vi.mock('@/features/auth/views/ForbiddenView.vue', () => ({ default: { render: () => null } }))
vi.mock('@/features/settings/views/SettingsLayout.vue', () => ({ default: { render: () => null } }))
vi.mock('@/shared/layout/MainLayout/ModuleUnderConstruction.vue', () => ({ default: { render: () => null } }))

function session(role: Role): AuthResponse {
  return {
    access_token: 'access-1',
    token_type: 'bearer',
    user: { id: '3fa85f64-5717-4562-b3fc-2c963f66afa6', name: 'Carlos André', email: 'carlos@ristoapp.com.br' },
    company: { id: '7d9b6264-b522-4ef8-a28a-8141443f8c85', trade_name: 'Matriz', role },
  }
}

let router: Router

beforeEach(() => {
  setActivePinia(createPinia())
  // No session unless the test gives one: the first navigation of a mount without a push
  // must not call the real API and leak into the next test
  vi.spyOn(authService, 'refresh').mockRejectedValue(new Error('no session'))
  router = createAppRouter(createMemoryHistory(), { reload: vi.fn() })
  installAuthGuard(router)
})

afterEach(() => {
  vi.restoreAllMocks()
})

function navigation(accessRole: string | null) {
  let result!: ReturnType<typeof useNavigation>
  mount(
    defineComponent({
      setup() {
        result = useNavigation()
        return () => null
      },
    }),
    {
      global: {
        plugins: [router],
        provide: { [CURRENT_USER as symbol]: computed(() => ({ name: 'Carlos', email: 'c@r.com', role: null, accessRole })) },
      },
    },
  )
  return result
}

describe('team route', () => {
  it('opens the settings home page instead of the team page', async () => {
    // case 13, changed by NAV-03 (case 1): /configuracoes is the home page, no redirect
    vi.spyOn(authService, 'refresh').mockResolvedValue(session('admin'))

    await router.push('/configuracoes')

    expect(router.currentRoute.value.fullPath).toBe('/configuracoes')
    expect(router.currentRoute.value.name).toBe('configuracoes')
  })

  it('shows "access denied" to a cook', async () => {
    // case 14
    vi.spyOn(authService, 'refresh').mockResolvedValue(session('cook'))

    await router.push('/configuracoes/equipe')

    expect(router.currentRoute.value.name).toBe('forbidden')
  })

  it.each(['stockist', 'cook'])('shows Configurações to a %s', (role) => {
    // case 15, changed by NAV-03 (case 6): the parent route has no roles
    const { items } = navigation(role)

    expect(items.value.map((item) => item.label)).toContain('Configurações')
  })

  it('shows Configurações to an admin, last in the sidebar', () => {
    // case 16
    const { items } = navigation('admin')

    expect(items.value.at(-1)).toMatchObject({ label: 'Configurações', name: 'configuracoes' })
    expect(router.getRoutes().find((route) => route.meta.title === 'Configurações')?.meta.nav?.order).toBe(60)
  })

  it('builds the breadcrumb and the active item from the routes', async () => {
    // case 17
    vi.spyOn(authService, 'refresh').mockResolvedValue(session('admin'))
    await router.push('/configuracoes/equipe')

    const { breadcrumb, activeName } = navigation('admin')

    // NAV-03 case 4: the group, as text, between Configurações and the page
    expect(breadcrumb.value.map((item) => item.label)).toEqual(['Início', 'Configurações', 'Restaurante', 'Equipe'])
    expect(breadcrumb.value[2]!.to).toBeUndefined()
    expect(router.resolve(breadcrumb.value[1]!.to!).fullPath).toBe('/configuracoes')
    expect(activeName.value).toBe('configuracoes')
  })

  it('shows "access denied" to a stockist on the registration page (Team 05)', async () => {
    // Team 05, case 31
    vi.spyOn(authService, 'refresh').mockResolvedValue(session('stockist'))

    await router.push('/configuracoes/equipe/novo')

    expect(router.currentRoute.value.name).toBe('forbidden')
  })

  it('builds the registration breadcrumb with a link back to the list (Team 05)', async () => {
    // Team 05, case 32
    vi.spyOn(authService, 'refresh').mockResolvedValue(session('admin'))
    await router.push('/configuracoes/equipe/novo')

    const { breadcrumb, activeName } = navigation('admin')

    expect(router.currentRoute.value.name).toBe('equipe-novo')
    expect(breadcrumb.value.map((item) => item.label)).toEqual(['Início', 'Configurações', 'Restaurante', 'Equipe', 'Novo Membro'])
    expect(router.resolve(breadcrumb.value[3]!.to!).fullPath).toBe('/configuracoes/equipe')
    expect(activeName.value).toBe('configuracoes')
  })
})
