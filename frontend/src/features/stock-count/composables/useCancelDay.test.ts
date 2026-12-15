import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { mount } from '@vue/test-utils'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { defineComponent, h } from 'vue'

import { ApiError } from '@/shared/api/errors'

import { executionDetail, TODAY } from '../test-support/fixtures'
import { stockCountService } from '../service'
import { useCancelDay } from './useCancelDay'

function setup() {
  const client = new QueryClient()
  const invalidate = vi.spyOn(client, 'invalidateQueries')
  let api!: ReturnType<typeof useCancelDay>
  mount(
    defineComponent({
      setup() {
        api = useCancelDay()
        return () => h('div')
      },
    }),
    { global: { plugins: [[VueQueryPlugin, { queryClient: client }]] } },
  )
  return { api, invalidate }
}

afterEach(() => {
  vi.restoreAllMocks()
})

describe('useCancelDay', () => {
  it('cancels the day and reloads', async () => {
    // Stock-Count 09 · case 30
    const cancel = vi.spyOn(stockCountService, 'cancelDay').mockResolvedValue(executionDetail({ day_cancelled: true }))
    const { api, invalidate } = setup()

    expect(await api.cancel('r-1', TODAY, '  Feriado municipal ')).toBe('Dia cancelado.')
    expect(cancel).toHaveBeenCalledWith('r-1', TODAY, 'Feriado municipal')
    expect(invalidate).toHaveBeenCalledWith({ queryKey: ['stock-count'] })
  })

  it('shows the state error and reloads too', async () => {
    vi.spyOn(stockCountService, 'cancelDay').mockRejectedValue(new ApiError(409, 'OCCURRENCE_ALREADY_STARTED', 'x'))
    const { api, invalidate } = setup()

    expect(await api.cancel('r-1', TODAY, 'Feriado municipal')).toBeNull()
    expect(api.error.value).toBe('Este dia já foi iniciado e não pode ser cancelado.')
    expect(invalidate).toHaveBeenCalled()
  })
})
