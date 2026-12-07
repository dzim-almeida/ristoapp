import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { mount } from '@vue/test-utils'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { defineComponent } from 'vue'

import { ApiError } from '@/shared/api/errors'

import { MANUAL_MOVEMENT_GONE } from '../constants'
import { ITEM_ID, movement } from '../fixtures'
import { movementsService } from '../service'
import type { CreateMovementPayload } from '../types'
import { toMovementFeedback, useCreateMovement } from './useCreateMovement'

const PAYLOAD: CreateMovementPayload = {
  movement_type: 'purchase',
  item_id: ITEM_ID,
  quantity: '15',
  unit: 'kg',
  cost: { unit_price: '100.00' },
  received_at: '2026-12-03T13:00:00.000Z',
}

function setup() {
  const queryClient = new QueryClient()
  const invalidate = vi.spyOn(queryClient, 'invalidateQueries')
  let api!: ReturnType<typeof useCreateMovement>
  mount(
    defineComponent({
      setup() {
        api = useCreateMovement()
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

describe('useCreateMovement', () => {
  it('sends the payload and reloads the stock and movements queries', async () => {
    // Transactions 06 · case 17
    const create = vi.spyOn(movementsService, 'createMovement').mockResolvedValue(movement())
    const { api, invalidate } = setup()

    const result = await api.submit(PAYLOAD)

    expect(create).toHaveBeenCalledWith(PAYLOAD)
    expect(result).toEqual({ movement: movement() })
    expect(invalidate).toHaveBeenCalledWith({ queryKey: ['inventory'] })
  })

  it('turns the refusals into the feedback of the panel', async () => {
    // Transactions 06 · case 18
    vi.spyOn(movementsService, 'createMovement').mockRejectedValue(
      new ApiError(422, 'RECEIVED_AT_IN_FUTURE', 'A data do recebimento não pode ser no futuro.', {
        received_at: 'A data do recebimento não pode ser no futuro.',
      }),
    )
    const { api } = setup()

    // Transactions 20 · case 02: the receipt in the future lands on its field
    expect(await api.submit(PAYLOAD)).toEqual({
      feedback: {
        alert: null,
        fields: { receivedDate: 'A data do recebimento não pode estar no futuro.' },
        dropItem: false,
        dropPackage: false,
        reloadItem: false,
        semiLots: false,
      },
    })
    // Transactions 20 D4: an old screen that still sends a Saída hears why
    expect(toMovementFeedback(new ApiError(422, 'MANUAL_MOVEMENT_NOT_ALLOWED', 'x')).alert).toBe(MANUAL_MOVEMENT_GONE)
    expect(toMovementFeedback(new ApiError(409, 'ITEM_INACTIVE', 'x'))).toEqual({
      alert: 'Este insumo está inativo. Reative-o antes de continuar.',
      fields: {},
      dropItem: true,
      dropPackage: false,
      reloadItem: false,
      semiLots: false,
    })
    expect(
      toMovementFeedback(
        new ApiError(422, 'VALIDATION_ERROR', 'Dados inválidos.', {
          quantity: 'Em g e ml, informe a quantidade sem casas decimais.',
          'cost.unit_price': 'Informe um valor maior que zero.',
          reason: 'Texto muito curto.',
        }),
      ).fields,
    ).toEqual({
      quantity: 'Em g e ml, informe a quantidade sem casas decimais.',
      cost: 'Informe um valor maior que zero.',
      reason: 'Texto muito curto.',
    })
    expect(toMovementFeedback(new ApiError(0, 'NETWORK_ERROR', 'x')).alert).toBe(
      'Não foi possível registrar o lançamento. Tente novamente.',
    )
    expect(toMovementFeedback(new ApiError(403, 'FORBIDDEN_ROLE', 'x')).alert).toBe('Seu acesso mudou. Recarregue a página.')
  })

  it('points a refused lot of a semi-prepared item to the lots (Transactions 21 §11)', () => {
    const feedback = toMovementFeedback(new ApiError(422, 'SEMI_LOT_MANUAL_NOT_ALLOWED', 'Semi-preparado com lote não pode ser lançado à mão.'))
    expect(feedback).toEqual({
      alert: 'Semi-preparado com lote não pode ser lançado à mão.',
      fields: {},
      dropItem: false,
      dropPackage: false,
      reloadItem: false,
      semiLots: true,
    })
  })

  it('points the package refusals to the panel (Transactions 09)', () => {
    // Transactions 09 · case 12
    expect(toMovementFeedback(new ApiError(404, 'PACKAGE_NOT_FOUND', 'Embalagem não encontrada.'))).toEqual({
      alert: 'Esta embalagem não existe mais. Escolha outra.',
      fields: {},
      dropItem: false,
      dropPackage: true,
      reloadItem: true,
      semiLots: false,
    })
    const inactive = 'Esta embalagem está inativa. Escolha outra ou reative-a no cadastro do insumo.'
    expect(toMovementFeedback(new ApiError(409, 'PACKAGE_INACTIVE', inactive, { package_id: inactive }))).toEqual({
      alert: null,
      fields: { packageId: inactive },
      dropItem: false,
      dropPackage: true,
      reloadItem: true,
      semiLots: false,
    })
    const notExact = 'Com esta embalagem, a quantidade não fecha num valor exato do estoque. Lance pela unidade.'
    expect(
      toMovementFeedback(new ApiError(422, 'PACKAGE_QUANTITY_NOT_EXACT', notExact, { quantity: notExact })).fields,
    ).toEqual({ quantity: notExact })
  })
})
