import { flushPromises, mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'
import { defineComponent, h } from 'vue'
import { createMemoryHistory, createRouter } from 'vue-router'

import { useOverviewFilters } from './useOverviewFilters'

async function setup(path: string) {
  const router = createRouter({ history: createMemoryHistory(), routes: [{ path: '/contagem', component: { render: () => null } }] })
  await router.push(path)
  let api!: ReturnType<typeof useOverviewFilters>
  mount(
    defineComponent({
      setup() {
        api = useOverviewFilters()
        return () => h('div')
      },
    }),
    { global: { plugins: [router] } },
  )
  return { router, api }
}

describe('useOverviewFilters', () => {
  it('ignores the old tab parameter and writes the URL without it', async () => {
    // Stock-Count 54 · case 12
    const { router, api } = await setup('/contagem?aba=rotinas&busca=carnes&pagina=3')

    expect(api.filters.value).toMatchObject({ search: 'carnes', page: 3 })

    await api.setFilters({ status: 'completed' })
    await flushPromises()

    expect(router.currentRoute.value.query).toEqual({ busca: 'carnes', situacao: 'concluida' })
  })

  it('goes back to page 1 when a filter changes, and keeps the page when paging', async () => {
    const { router, api } = await setup('/contagem?pagina=4')

    await api.setPage(2)
    expect(router.currentRoute.value.query).toEqual({ pagina: '2' })

    await api.setFilters({ origin: 'ad_hoc' })
    expect(router.currentRoute.value.query).toEqual({ origem: 'avulsa' })
  })

  it('applies the search and clears everything', async () => {
    const { router, api } = await setup('/contagem?aba=rotinas&situacao=aguardando')

    expect(api.hasActiveFilters.value).toBe(true)
    api.searchText.value = '  bebidas '
    await api.applySearch()
    expect(router.currentRoute.value.query).toEqual({ busca: 'bebidas', situacao: 'aguardando' })

    await api.clear()
    expect(router.currentRoute.value.query).toEqual({})
    expect(api.searchText.value).toBe('')
    expect(api.hasActiveFilters.value).toBe(false)
  })
})
