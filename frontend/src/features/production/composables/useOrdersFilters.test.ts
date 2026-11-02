import { mount } from '@vue/test-utils'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { defineComponent } from 'vue'
import { createMemoryHistory, createRouter } from 'vue-router'

import { useOrdersFilters } from './useOrdersFilters'

async function setup(path: string) {
  const router = createRouter({
    history: createMemoryHistory(),
    routes: [{ path: '/producao', component: { render: () => null } }],
  })
  await router.push(path)
  let api!: ReturnType<typeof useOrdersFilters>
  mount(
    defineComponent({
      setup() {
        api = useOrdersFilters()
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

describe('useOrdersFilters', () => {
  it('writes the status and goes back to page 1', async () => {
    // Production 04 · case 03
    const { api, replace } = await setup('/producao?pagina=3')

    await api.setStatus('completed')

    expect(replace).toHaveBeenLastCalledWith({ query: { status: 'concluidas' } })
  })

  it('waits 300 ms before the search reaches the URL', async () => {
    vi.useFakeTimers()
    const { api, replace } = await setup('/producao?status=pendentes')

    api.searchText.value = 'molho'
    await vi.advanceTimersByTimeAsync(299)
    expect(replace).not.toHaveBeenCalled()
    await vi.advanceTimersByTimeAsync(1)

    expect(replace).toHaveBeenLastCalledWith({ query: { busca: 'molho', status: 'pendentes' } })
  })

  it('writes the category and the period, back to page 1', async () => {
    const category = '6f1c2a3b-4d5e-4f60-8a71-b2c3d4e5f601'
    const { api, replace } = await setup('/producao?pagina=3')

    await api.setCategory(category)
    expect(replace).toHaveBeenLastCalledWith({ query: { categoria: category } })

    await api.setPeriod('mes')
    expect(replace).toHaveBeenLastCalledWith({ query: { categoria: category, periodo: 'mes' } })
  })

  it('shows the calendar of "Personalizado" and writes the URL only with both days', async () => {
    const { api, replace } = await setup('/producao')

    await api.setPeriod('personalizado')
    expect(api.periodChoice.value).toBe('personalizado')
    expect(replace).not.toHaveBeenCalled()

    await api.setCustomRange({ start: '2026-10-01', end: null })
    expect(replace).not.toHaveBeenCalled()
    await api.setCustomRange({ start: '2026-10-01', end: '2026-10-15' })

    expect(replace).toHaveBeenLastCalledWith({ query: { periodo: 'personalizado', de: '2026-10-01', ate: '2026-10-15' } })
  })

  it('clears every filter', async () => {
    const { api, replace } = await setup('/producao?busca=molho&status=canceladas&periodo=hoje&pagina=2')

    expect(api.hasActiveFilters.value).toBe(true)
    await api.clear()

    expect(replace).toHaveBeenLastCalledWith({ query: {} })
  })
})
