import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { mount } from '@vue/test-utils'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { defineComponent } from 'vue'

import { ApiError } from '@/shared/api/errors'

import { salesKeys } from '../constants'
import { postingDetail } from '../fixtures'
import { salesService } from '../service'
import { useConfirmValue } from './useConfirmValue'

function setup() {
  const queryClient = new QueryClient()
  let values!: ReturnType<typeof useConfirmValue>
  mount(
    defineComponent({
      setup: () => {
        values = useConfirmValue()
        return () => null
      },
    }),
    { global: { plugins: [[VueQueryPlugin, { queryClient }]] } },
  )
  return { values, queryClient, invalidate: vi.spyOn(queryClient, 'invalidateQueries') }
}

afterEach(() => vi.restoreAllMocks())

describe('useConfirmValue', () => {
  it('keeps the answer as the posting and reads the sales and the counts again', async () => {
    // Sales 32 · case 14
    const confirmed = postingDetail({ value_confirmed_by_name: 'Rafael Souza' })
    vi.spyOn(salesService, 'confirmValue').mockResolvedValue(confirmed)
    const { values, queryClient, invalidate } = setup()

    expect(await values.confirm(confirmed.id)).toBeNull()

    expect(queryClient.getQueryData(salesKeys.posting(confirmed.id))).toEqual(confirmed)
    expect(invalidate).toHaveBeenCalledWith({ queryKey: ['sales'] })
    expect(invalidate).toHaveBeenCalledWith({ queryKey: ['stock-count'] })
    expect(values.confirming.value).toBe(false)
  })

  it('does not read anything again on an unknown failure', async () => {
    vi.spyOn(salesService, 'confirmValue').mockRejectedValue(new ApiError(503, 'SERVICE_UNAVAILABLE', 'Fora do ar'))
    const { values, invalidate } = setup()

    expect(await values.confirm(postingDetail().id)).toBe('Não foi possível confirmar. Tente de novo.')
    expect(invalidate).not.toHaveBeenCalled()
  })
})
