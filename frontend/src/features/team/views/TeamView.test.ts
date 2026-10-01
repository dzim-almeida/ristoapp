import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { h } from 'vue'
import { createMemoryHistory, createRouter, type Router } from 'vue-router'

import { useAuthStore } from '@/features/auth/store'
import { BaseTooltipProvider } from '@/shared/components'

import { teamService } from '../service'
import type { Paginated, TeamMember } from '../types'
import TeamView from './TeamView.vue'

function page(names: string[], meta: Partial<Paginated<TeamMember>['meta']> = {}): Paginated<TeamMember> {
  return {
    data: names.map((name, index) => ({
      id: `00000000-0000-4000-8000-00000000000${index}`,
      user_id: `10000000-0000-4000-8000-00000000000${index}`,
      name,
      email: `${index}@ristoapp.com`,
      phone: null,
      role: 'cook',
      status: 'active',
      joined_at: '2024-06-15T12:00:00Z',
    })),
    meta: { page: 1, page_size: 20, total_items: names.length, total_pages: 1, ...meta },
  }
}

let router: Router
let wrapper: VueWrapper | undefined

async function mountView(path: string) {
  router = createRouter({
    history: createMemoryHistory(),
    routes: [{ path: '/configuracoes/equipe', name: 'equipe', component: { render: () => null } }],
  })
  await router.push(path)
  wrapper = mount(
    { render: () => h(BaseTooltipProvider, () => h(TeamView)) },
    { attachTo: document.body, global: { plugins: [router, [VueQueryPlugin, { queryClient: new QueryClient({ defaultOptions: { queries: { retry: false } } }) }]] } },
  )
  await flushPromises()
}

beforeEach(() => {
  setActivePinia(createPinia())
  useAuthStore().setSession({
    access_token: 't',
    token_type: 'bearer',
    user: { id: '99999999-9999-4999-8999-999999999999', name: 'Admin', email: 'admin@ristoapp.com' },
    company: { id: '7d9b6264-b522-4ef8-a28a-8141443f8c85', trade_name: 'Matriz', role: 'admin' },
  })
  vi.spyOn(teamService, 'getSummary').mockResolvedValue({ total: 1, admin: 1, stockist: 0, cook: 0 })
})

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
  document.body.innerHTML = ''
  vi.restoreAllMocks()
})

describe('TeamView', () => {
  it('moves to the last page when the page asked is past the end', async () => {
    // case 24
    vi.spyOn(teamService, 'listMembers').mockResolvedValue(page([], { page: 4, total_items: 50, total_pages: 3 }))

    await mountView('/configuracoes/equipe?pagina=4')
    await flushPromises()

    expect(router.currentRoute.value.query).toEqual({ pagina: '3' })
  })

  it('keeps the current rows, busy, while the next page loads', async () => {
    // case 25
    let answer!: (value: Paginated<TeamMember>) => void
    const list = vi.spyOn(teamService, 'listMembers').mockResolvedValueOnce(page(['Pessoa Um'], { total_items: 30, total_pages: 2 }))
    await mountView('/configuracoes/equipe')
    list.mockReturnValueOnce(new Promise((resolve) => (answer = resolve)))

    await router.replace({ query: { pagina: '2' } })
    await flushPromises()

    expect(document.querySelector('table')!.getAttribute('aria-busy')).toBe('true')
    expect(document.body.textContent).toContain('Pessoa Um')

    answer(page(['Pessoa Dois'], { page: 2, total_items: 30, total_pages: 2 }))
    await flushPromises()
    expect(document.querySelector('table')!.getAttribute('aria-busy')).toBeNull()
    expect(document.body.textContent).toContain('Pessoa Dois')
  })

  it('renders the heading and the four indicators', async () => {
    vi.spyOn(teamService, 'listMembers').mockResolvedValue(page(['Pessoa Um']))

    await mountView('/configuracoes/equipe')

    expect(document.querySelector('h1')?.textContent).toBe('Gestão de Equipe')
    expect(document.querySelectorAll('[data-part="summary"] li')).toHaveLength(4)
  })
})
