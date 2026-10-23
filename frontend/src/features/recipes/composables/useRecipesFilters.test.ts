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

  it('clears every filter', async () => {
    const { api, replace } = await setup('/fichas-tecnicas?busca=a&tipo=prato&status=ativas&saude=alerta&pagina=2')
    expect(api.hasActiveFilters.value).toBe(true)

    await api.clear()

    expect(replace).toHaveBeenLastCalledWith({ query: {} })
  })
})
