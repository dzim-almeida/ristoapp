import { flushPromises } from '@vue/test-utils'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { withSetup } from '../test-support/test-utils'
import { useListFilters } from './useListFilters'
import { usePeriod } from './usePeriod'

const GROUP = '3fa85f64-5717-4562-b3fc-2c963f66afa6'

beforeEach(() => {
  vi.useFakeTimers()
})
afterEach(() => {
  vi.useRealTimers()
})

describe('useListFilters', () => {
  it('waits 300 ms to search, and goes back to the first page', async () => {
    // case 02
    const { api, router } = await withSetup(() => useListFilters('items'), { path: '/painel/insumos?periodo=ano&ano=2026&pagina=3' })
    api.searchText.value = ' filé '
    await vi.advanceTimersByTimeAsync(299)
    expect(router.currentRoute.value.query).toEqual({ periodo: 'ano', ano: '2026', pagina: '3' })

    await vi.advanceTimersByTimeAsync(1)
    await flushPromises()

    expect(router.currentRoute.value.query).toEqual({ periodo: 'ano', ano: '2026', busca: 'filé' })
  })

  it('goes back to the first page with another filter, and keeps the others', async () => {
    const { api, router } = await withSetup(() => useListFilters('items'), { path: `/painel/insumos?busca=file&pagina=3` })

    await api.change({ groupId: GROUP })

    expect(router.currentRoute.value.query).toEqual({ busca: 'file', grupo: GROUP })
    expect(api.narrowed.value).toBe(true)
  })

  it('loses the group and the page with another period', async () => {
    const { api, router } = await withSetup(() => ({ list: useListFilters('items'), period: usePeriod() }), {
      path: `/painel/insumos?periodo=ano&ano=2026&busca=file&grupo=${GROUP}&pagina=3`,
    })

    await api.period.select({ period: 'last_cycle' })

    expect(router.currentRoute.value.query).toEqual({ busca: 'file', periodo: 'ultimo-ciclo' })
    expect(api.list.filters.value).toMatchObject({ search: 'file', groupId: null, page: 1 })
  })

  it('clears what narrows the list, and keeps the period and the order', async () => {
    const { api, router } = await withSetup(() => useListFilters('dishes'), { path: '/painel/pratos?periodo=ultimo-ciclo&busca=file&fora=1&ordem=nome' })

    await api.clear()
    await vi.advanceTimersByTimeAsync(300)

    expect(router.currentRoute.value.query).toEqual({ periodo: 'ultimo-ciclo', ordem: 'nome' })
    expect(api.searchText.value).toBe('')
    expect(api.narrowed.value).toBe(false)
  })

  it('follows the URL when the user goes back', async () => {
    const { api, router } = await withSetup(() => useListFilters('items'), { path: '/painel/insumos?busca=file' })

    await router.replace('/painel/insumos?busca=costela')
    await flushPromises()

    expect(api.searchText.value).toBe('costela')
  })
})
