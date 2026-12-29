import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { mount } from '@vue/test-utils'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { defineComponent } from 'vue'

import { ApiError } from '@/shared/api/errors'

import { OUTGOING, movement } from '../fixtures'
import { movementsService } from '../service'
import { toReversalFeedback, useReverseMovement } from './useReverseMovement'

const PAYLOAD = { reason: 'Saída lançada em duplicidade.', password: 'Senha@2026' }

function setup() {
  const queryClient = new QueryClient()
  const invalidate = vi.spyOn(queryClient, 'invalidateQueries')
  let api!: ReturnType<typeof useReverseMovement>
  mount(
    defineComponent({
      setup() {
        api = useReverseMovement()
        return () => null
      },
    }),
    { global: { plugins: [[VueQueryPlugin, { queryClient }]] } },
  )
  return { api, invalidate }
}

afterEach(() => {
  vi.restoreAllMocks()
})

describe('useReverseMovement', () => {
  it('sends the password and the trimmed justification, then reloads the stock queries', async () => {
    // Transactions 07 · case 09
    const reversal = movement({ movement_type: 'reversal', reversal_of: { id: OUTGOING.id, code: OUTGOING.code } })
    const reverse = vi.spyOn(movementsService, 'reverseMovement').mockResolvedValue(reversal)
    const { api, invalidate } = setup()

    expect(await api.reverse(OUTGOING.id, PAYLOAD)).toEqual({ reversal })
    expect(reverse).toHaveBeenCalledWith(OUTGOING.id, PAYLOAD)
    expect(invalidate).toHaveBeenCalledWith(expect.objectContaining({ queryKey: ['inventory'] }))
  })

  it('puts a wrong password on the password field', async () => {
    // Transactions 07 · case 10 (clearing and focusing the field: ReversalDialog)
    vi.spyOn(movementsService, 'reverseMovement').mockRejectedValue(
      new ApiError(422, 'INVALID_PASSWORD', 'Senha incorreta.', { password: 'Senha incorreta.' }),
    )
    const { api, invalidate } = setup()

    expect(await api.reverse(OUTGOING.id, PAYLOAD)).toEqual({
      feedback: { alert: null, fields: { password: 'Senha incorreta.' }, closeWith: null, blocked: false },
    })
    expect(invalidate).not.toHaveBeenCalled()
  })

  it.each([
    ['MOVEMENT_ALREADY_REVERSED', 409, 'Este lançamento já foi estornado.'],
    ['MOVEMENT_NOT_FOUND', 404, 'Este lançamento não existe mais.'],
  ])('closes on %s and reloads the list', async (code, status, notice) => {
    // Transactions 07 · case 11
    vi.spyOn(movementsService, 'reverseMovement').mockRejectedValue(new ApiError(status, code, 'x'))
    const { api, invalidate } = setup()

    expect(await api.reverse(OUTGOING.id, PAYLOAD)).toEqual({ feedback: { alert: null, fields: {}, closeWith: notice, blocked: false } })
    expect(invalidate).toHaveBeenCalledWith(expect.objectContaining({ queryKey: ['inventory'] }))
  })

  it('explains the other refusals', () => {
    // Transactions 07 · case 12
    expect(toReversalFeedback(new ApiError(409, 'INSUFFICIENT_STOCK', 'Saldo insuficiente. Disponível: 5,5 kg.')).alert).toBe(
      'Saldo insuficiente. Disponível: 5,5 kg. Corrija com um ajuste.',
    )
    expect(toReversalFeedback(new ApiError(409, 'ITEM_INACTIVE', 'x')).alert).toBe('Reative o insumo antes de estornar.')
    expect(toReversalFeedback(new ApiError(0, 'NETWORK_ERROR', 'x')).alert).toBe('Não foi possível estornar. Tente novamente.')
  })
})
