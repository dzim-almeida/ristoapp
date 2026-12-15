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
  it('clears the filters of the other tab and goes back to page 1 when the tab changes', async () => {
    // Stock-Count 07 · case 16
    const { router, api } = await setup('/contagem?aba=rotinas&busca=carnes&frequencia=semanal&pagina=3')

    await api.setTab('executions')
    await flushPromises()

    expect(router.currentRoute.value.query).toEqual({})
    expect(api.filters.value.executions.page).toBe(1)
    expect(api.searchText.value).toBe('')

    await api.setExecutions({ status: 'completed' })
    await api.setTab('routines')
    await flushPromises()
    expect(router.currentRoute.value.query).toEqual({ aba: 'rotinas' })
  })

  it('goes back to page 1 when a filter changes, and keeps the page when paging', async () => {
    const { router, api } = await setup('/contagem?pagina=4')

    await api.setPage(2)
    expect(router.currentRoute.value.query).toEqual({ pagina: '2' })

    await api.setExecutions({ origin: 'ad_hoc' })
    expect(router.currentRoute.value.query).toEqual({ origem: 'avulsa' })
  })

  it('applies the search of the open tab and clears everything', async () => {
    const { router, api } = await setup('/contagem?aba=rotinas&situacao=pausada')

    expect(api.hasActiveFilters.value).toBe(true)
    api.searchText.value = '  bebidas '
    await api.applySearch()
    expect(router.currentRoute.value.query).toEqual({ aba: 'rotinas', busca: 'bebidas', situacao: 'pausada' })

    await api.clear()
    expect(router.currentRoute.value.query).toEqual({ aba: 'rotinas' })
    expect(api.searchText.value).toBe('')
    expect(api.hasActiveFilters.value).toBe(false)
  })
})
