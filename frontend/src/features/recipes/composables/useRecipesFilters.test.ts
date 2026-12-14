import { mount } from '@vue/test-utils'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { defineComponent } from 'vue'
import { createMemoryHistory, createRouter } from 'vue-router'

import { useRecipesFilters } from './useRecipesFilters'

async function setup(path: string) {
  const router = createRouter({
    history: createMemoryHistory(),
    routes: [{ path: '/fichas-tecnicas', component: { render: () => null } }],
  })
  await router.push(path)
  let api!: ReturnType<typeof useRecipesFilters>
  mount(
    defineComponent({
      setup() {
        api = useRecipesFilters()
        return () => null
      },
    }),
    { global: { plugins: [router] } },
  )
  return { api, replace: vi.spyOn(router, 'replace') }
}

afterEach(() => {
  vi.useRealTimers()
  vi.restoreAllMocks()
})

describe('useRecipesFilters', () => {
  it('writes the type and goes back to page 1', async () => {
    // case 03
    const { api, replace } = await setup('/fichas-tecnicas?pagina=3')

    await api.setType('sub_recipe')

    expect(replace).toHaveBeenLastCalledWith({ query: { tipo: 'sub-receita' } })
  })

  it('waits 300 ms before the search reaches the URL', async () => {
    vi.useFakeTimers()
    const { api, replace } = await setup('/fichas-tecnicas')

    api.searchText.value = 'molho'
    await vi.advanceTimersByTimeAsync(299)
    expect(replace).not.toHaveBeenCalled()
    await vi.advanceTimersByTimeAsync(1)
    expect(replace).toHaveBeenLastCalledWith({ query: { busca: 'molho' } })
  })

  it('keeps search and status and clears category and health when the tab changes', async () => {
    // Tech-spec 21 case 5 (D2)
    const { api, replace } = await setup(
      '/fichas-tecnicas?busca=mol&status=ativas&saude=alerta&pagina=3&categoria=7c0e8a3e-1f5b-4c2a-9d3e-2b1f0a9c8d7e',
    )

    await api.setType('sub_recipe')

    expect(replace).toHaveBeenLastCalledWith({ query: { busca: 'mol', status: 'ativas', tipo: 'sub-receita' } })
  })

  it('goes back to the dishes tab without writing the default', async () => {
    const { api, replace } = await setup('/fichas-tecnicas?tipo=sub-receita&busca=mol')

    await api.setType('final_dish')

    expect(replace).toHaveBeenLastCalledWith({ query: { busca: 'mol' } })
  })

  it('clears every filter but keeps the tab, which is not a filter', async () => {
    const { api, replace } = await setup('/fichas-tecnicas?busca=a&tipo=sub-receita&status=ativas&pagina=2')
    expect(api.hasActiveFilters.value).toBe(true)

    await api.clear()

    expect(replace).toHaveBeenLastCalledWith({ query: { tipo: 'sub-receita' } })
  })

  it('has no active filter on a tab alone', async () => {
    const { api } = await setup('/fichas-tecnicas?tipo=sub-receita')

    expect(api.hasActiveFilters.value).toBe(false)
  })
})
