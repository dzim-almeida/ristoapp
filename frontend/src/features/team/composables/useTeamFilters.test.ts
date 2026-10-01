import { mount } from '@vue/test-utils'
import MockAdapter from 'axios-mock-adapter'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { defineComponent } from 'vue'
import { createMemoryHistory, createRouter, type Router } from 'vue-router'

import { http } from '@/shared/api/client'
import { configureSession } from '@/shared/api/session'

import { teamService } from '../service'
import { useTeamFilters } from './useTeamFilters'

let router: Router

async function setup(path = '/configuracoes/equipe') {
  router = createRouter({
    history: createMemoryHistory(),
    routes: [{ path: '/configuracoes/equipe', name: 'equipe', component: { render: () => null } }],
  })
  await router.push(path)
  let api!: ReturnType<typeof useTeamFilters>
  mount(
    defineComponent({
      setup() {
        api = useTeamFilters()
        return () => null
      },
    }),
    { global: { plugins: [router] } },
  )
  const replace = vi.spyOn(router, 'replace')
  return { api, replace }
}

beforeEach(() => {
  vi.useFakeTimers()
})

afterEach(() => {
  vi.useRealTimers()
  vi.restoreAllMocks()
})

describe('useTeamFilters', () => {
  it('waits 300 ms after the last key before touching the URL', async () => {
    // cases 18 and 19
    const { api, replace } = await setup()

    api.setSearch('ana')
    await vi.advanceTimersByTimeAsync(299)
    expect(replace).not.toHaveBeenCalled()

    await vi.advanceTimersByTimeAsync(1)
    expect(replace).toHaveBeenCalledWith({ query: { busca: 'ana' } })
  })

  it('applies the search at once on Enter', async () => {
    // case 20
    const { api, replace } = await setup()

    api.setSearch('ana')
    await api.applySearch()

    expect(replace).toHaveBeenCalledWith({ query: { busca: 'ana' } })
  })

  it('goes back to page 1 when the role changes', async () => {
    // case 21
    const { api, replace } = await setup('/configuracoes/equipe?pagina=3')

    await api.setRole('stockist')

    expect(replace).toHaveBeenCalledWith({ query: { cargo: 'stockist' } })
  })

  it('clears every filter', async () => {
    // case 22
    const { api, replace } = await setup('/configuracoes/equipe?busca=ana&cargo=cook&status=active&pagina=2')
    expect(api.hasActiveFilters.value).toBe(true)

    await api.clear()

    expect(replace).toHaveBeenCalledWith({ query: {} })
    expect(api.searchText.value).toBe('')
  })

  it('reads the filters from the URL', async () => {
    const { api } = await setup('/configuracoes/equipe?busca=ana&status=pending&pagina=2')

    expect(api.filters.value).toEqual({ search: 'ana', role: null, status: 'pending', page: 2 })
  })
})

describe('teamService.listMembers', () => {
  const mock = new MockAdapter(http)

  beforeEach(() => {
    configureSession({ getAccessToken: () => 'token', refreshSession: () => Promise.reject(new Error('x')), onSessionExpired: () => {} })
  })

  afterEach(() => mock.reset())

  it('sends only page and page_size without filters', async () => {
    // case 23
    mock.onGet('/team/members').reply(200, {
      success: true,
      data: [],
      meta: { page: 1, page_size: 20, total_items: 0, total_pages: 0 },
    })

    await teamService.listMembers({ search: '', role: null, status: null, page: 1 })

    expect(mock.history.get[0]!.params).toEqual({ page: 1, page_size: 20 })
  })

  it('sends the filled filters, the search trimmed', async () => {
    mock.onGet('/team/members').reply(200, { success: true, data: [], meta: { page: 2, page_size: 20, total_items: 0, total_pages: 0 } })

    await teamService.listMembers({ search: ' ana ', role: 'cook', status: 'pending', page: 2 })

    expect(mock.history.get[0]!.params).toEqual({ page: 2, page_size: 20, search: 'ana', role: 'cook', status: 'pending' })
  })
})
