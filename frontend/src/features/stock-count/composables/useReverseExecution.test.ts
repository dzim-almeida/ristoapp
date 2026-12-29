import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { mount } from '@vue/test-utils'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { defineComponent, h } from 'vue'

import { ApiError } from '@/shared/api/errors'

import { executionDetail } from '../test-support/fixtures'
import { stockCountService } from '../service'
import { useReverseExecution } from './useReverseExecution'

const ID = executionDetail().id
const BODY = { reason: 'Contagem feita no depósito errado.', password: 'senha-ficticia' }

function setup() {
  const client = new QueryClient()
  const invalidate = vi.spyOn(client, 'invalidateQueries')
  let api!: ReturnType<typeof useReverseExecution>
  mount(
    defineComponent({
      setup() {
        api = useReverseExecution()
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

describe('useReverseExecution', () => {
  it('reverses and reads the count again', async () => {
    // Stock-Count 20 · case 3
    const reverse = vi.spyOn(stockCountService, 'reverseExecution').mockResolvedValue(executionDetail({ reversed_at: '2026-11-26T12:00:00Z' }))
    const { api, invalidate } = setup()
    expect(await api.reverse(ID, BODY)).toBe(true)
    expect(reverse).toHaveBeenCalledWith(ID, BODY)
    expect(invalidate).toHaveBeenCalledWith({ queryKey: ['stock-count'] })
  })

  it('tells each refusal where the dialog shows it, and reads the count again after a failure', async () => {
    // Stock-Count 20 · case 3
    vi.spyOn(stockCountService, 'reverseExecution')
      .mockRejectedValueOnce(new ApiError(422, 'INVALID_PASSWORD', 'x', { password: 'x' }))
      .mockRejectedValueOnce(new ApiError(409, 'COUNT_ALREADY_REVERSED', 'x'))
      .mockRejectedValueOnce(
        new ApiError(409, 'COUNT_REVERSAL_BALANCE', 'x', {}, [
          { field: 'items', message: 'Água Mineral 500ml' },
          { field: 'items', message: 'Cerveja Lata' },
        ]),
      )
      .mockRejectedValueOnce(new ApiError(409, 'EXECUTION_STATUS_INVALID', 'Só uma contagem validada pode ser estornada.'))
      .mockRejectedValueOnce(new Error('network'))
    const { api, invalidate } = setup()

    expect(await api.reverse(ID, BODY)).toBe(false)
    expect(api.passwordError.value).toBe('Senha incorreta.')
    expect(api.error.value).toBeNull()
    expect(invalidate).toHaveBeenCalledWith({ queryKey: ['stock-count'] })

    await api.reverse(ID, BODY)
    expect(api.passwordError.value).toBeNull()
    expect(api.error.value).toBe('Esta contagem já foi estornada.')

    await api.reverse(ID, BODY)
    expect(api.refusal.value).toEqual({ code: 'COUNT_REVERSAL_BALANCE', lines: ['Água Mineral 500ml', 'Cerveja Lata'] })
    expect(api.error.value).toBeNull()

    await api.reverse(ID, BODY)
    expect(api.refusal.value).toBeNull()
    expect(api.error.value).toBe('Só uma contagem validada pode ser estornada.')

    await api.reverse(ID, BODY)
    expect(api.error.value).toBe('Não foi possível estornar agora. Tente novamente.')

    api.reset()
    expect(api.error.value).toBeNull()
  })
})
