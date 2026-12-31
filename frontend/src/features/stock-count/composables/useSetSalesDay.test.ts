import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { mount } from '@vue/test-utils'
import { afterEach, describe, expect, it, vi } from 'vitest'

import { ApiError } from '@/shared/api/errors'

import { stockCountService } from '../service'
import { executionDetail } from '../test-support/fixtures'
import { useSetSalesDay } from './useSetSalesDay'

afterEach(() => vi.restoreAllMocks())

function use() {
  const client = new QueryClient()
  const invalidate = vi.spyOn(client, 'invalidateQueries')
  let api!: ReturnType<typeof useSetSalesDay>
  mount({ setup: () => ((api = useSetSalesDay()), () => null) }, { global: { plugins: [[VueQueryPlugin, { queryClient: client }]] } })
  return { api, invalidate }
}

describe('useSetSalesDay (Stock-Count 61 · cases 11 and §9)', () => {
  it('saves the day and reads every screen of the counts again', async () => {
    const save = vi.spyOn(stockCountService, 'setSalesDay').mockResolvedValue(executionDetail())
    const { api, invalidate } = use()
    expect(await api.save('e-1', '2026-11-24')).toBe('Dia de vendas salvo.')
    expect(save).toHaveBeenCalledWith('e-1', '2026-11-24')
    expect(invalidate).toHaveBeenCalledWith({ queryKey: ['stock-count'] })
  })

  it('puts the refusal of the day in the field and the other errors in the alert', async () => {
    const save = vi.spyOn(stockCountService, 'setSalesDay')
    const { api } = use()
    const fail = (status: number, code: string, message = 'x') => save.mockRejectedValueOnce(new ApiError(status, code, message))

    fail(422, 'SALES_DAY_INVALID', 'Só uma contagem completa tem dia de vendas.')
    expect(await api.save('e-1', '2026-11-24')).toBeNull()
    expect([api.dayError.value, api.error.value]).toEqual(['Só uma contagem completa tem dia de vendas.', null])

    fail(409, 'EXECUTION_STATUS_INVALID')
    await api.save('e-1', '2026-11-24')
    expect([api.dayError.value, api.error.value]).toEqual([null, 'A contagem mudou de situação. Atualize a página.'])

    fail(404, 'EXECUTION_NOT_FOUND')
    await api.save('e-1', '2026-11-24')
    expect(api.error.value).toBe('Contagem não encontrada.')

    api.reset()
    expect(api.error.value).toBeNull()
  })
})
