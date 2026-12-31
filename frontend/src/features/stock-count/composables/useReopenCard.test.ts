import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { mount } from '@vue/test-utils'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { defineComponent, h } from 'vue'

import { ApiError } from '@/shared/api/errors'

import { stockCountService } from '../service'
import { useReopenCard } from './useReopenCard'

const CARD = { id: '4e5f6071-8293-4d0e-9f2a-3b4c5d6e7f80', name: 'Bebidas' }

afterEach(() => {
  vi.restoreAllMocks()
})

describe('useReopenCard', () => {
  it('reopens, reads every query of the module again and says why it could not (Stock-Count 71 · cases 17 and 18)', async () => {
    const reopen = vi
      .spyOn(stockCountService, 'reopenCard')
      .mockResolvedValueOnce(undefined)
      .mockRejectedValueOnce(new ApiError(409, 'EXECUTION_STATUS_INVALID', 'x'))
      .mockRejectedValueOnce(new ApiError(404, 'CARD_NOT_FOUND', 'x'))
    const client = new QueryClient()
    const invalidate = vi.spyOn(client, 'invalidateQueries')
    let api!: ReturnType<typeof useReopenCard>
    mount(
      defineComponent({
        setup() {
          api = useReopenCard()
          return () => h('div')
        },
      }),
      { global: { plugins: [[VueQueryPlugin, { queryClient: client }]] } },
    )

    expect(await api.reopen('e1', CARD)).toBe('Grupo Bebidas reaberto.')
    expect(reopen).toHaveBeenCalledWith('e1', CARD.id)
    // The prefix covers the keys of the admin and of the cook
    expect(invalidate).toHaveBeenCalledWith({ queryKey: ['stock-count'] })

    expect(await api.reopen('e1', CARD)).toBeNull()
    expect(api.error.value).toBe('O grupo não foi reaberto: a contagem já foi finalizada ou cancelada.')
    expect(await api.reopen('e1', CARD)).toBeNull()
    expect(api.error.value).toBe('Este grupo não existe mais nesta contagem. Atualize a página.')
  })
})
