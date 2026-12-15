import { mount } from '@vue/test-utils'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { defineComponent } from 'vue'
import { createMemoryHistory, createRouter, type Router } from 'vue-router'

import { useMovementsFilters } from './useMovementsFilters'

let router: Router

async function setup(path = '/movimentacoes') {
  router = createRouter({
    history: createMemoryHistory(),
    routes: [{ path: '/movimentacoes', name: 'movimentacoes', component: { render: () => null } }],
  })
  await router.push(path)
  let api!: ReturnType<typeof useMovementsFilters>
  mount(
    defineComponent({
      setup() {
        api = useMovementsFilters()
        return () => null
      },
    }),
    { global: { plugins: [router] } },
  )
  const replace = vi.spyOn(router, 'replace')
  return { api, replace }
}

describe('useMovementsFilters', () => {
  beforeEach(() => {
    vi.useFakeTimers()
  })

  afterEach(() => {
    vi.useRealTimers()
    vi.restoreAllMocks()
  })

  it('writes the search to the URL after 300 ms and goes back to page 1', async () => {
    // Transactions 05 · case 06
    const { api, replace } = await setup('/movimentacoes?pagina=3&tipo=descarte')

    api.searchText.value = 'file'
    await vi.advanceTimersByTimeAsync(299)
    expect(replace).not.toHaveBeenCalled()
    await vi.advanceTimersByTimeAsync(1)

    expect(replace).toHaveBeenLastCalledWith({ query: { busca: 'file', tipo: 'descarte' } })
  })

  it('clears every filter, the period back to "Este mês"', async () => {
    // Transactions 05 · case 07; default period of Transactions 20
    const { api, replace } = await setup('/movimentacoes?busca=file&tipo=descarte&periodo=hoje&pagina=2')

    await api.clear()

    expect(replace).toHaveBeenLastCalledWith({ query: {} })
    expect(api.searchText.value).toBe('')
  })

  it('shows the calendar for "Personalizado" and writes the days once chosen', async () => {
    // Transactions 05 · case 17 (the URL part)
    const { api, replace } = await setup()

    await api.setPeriod('personalizado')
    expect(api.periodChoice.value).toBe('personalizado')
    expect(replace).not.toHaveBeenCalled()

    await api.setCustomRange({ start: '2026-10-01', end: '2026-10-13' })
    expect(replace).toHaveBeenLastCalledWith({ query: { periodo: 'personalizado', de: '2026-10-01', ate: '2026-10-13' } })
  })

  it('changes type, category and period on page 1', async () => {
    const { api, replace } = await setup('/movimentacoes?pagina=4')

    await api.setType('entrada')
    expect(replace).toHaveBeenLastCalledWith({ query: { tipo: 'entrada' } })
    await api.setPeriod('7-dias')
    expect(replace).toHaveBeenLastCalledWith({ query: { tipo: 'entrada', periodo: '7-dias' } })
  })

  it('keeps the keys of the losses tab (Transactions 20 · case 07)', async () => {
    const { api, replace } = await setup('/movimentacoes?aba=perdas&causa=spoiled&perda-pagina=2')

    await api.setType('entrada')

    expect(replace).toHaveBeenLastCalledWith({ query: { aba: 'perdas', causa: 'spoiled', 'perda-pagina': '2', tipo: 'entrada' } })
  })
})
