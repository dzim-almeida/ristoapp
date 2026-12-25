import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { mount } from '@vue/test-utils'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { defineComponent, h } from 'vue'

import { ApiError } from '@/shared/api/errors'

import { stockCountService } from '../service'
import { DAVI, executionInProgress } from '../test-support/fixtures'
import { testRouter } from '../test-support/test-utils'
import { useAssignCard } from './useAssignCard'

const execution = executionInProgress()
const ID = execution.id
const CARD = { id: execution.groups[1]!.id, name: execution.groups[1]!.name }

async function setup<T>(use: () => T) {
  const router = testRouter()
  await router.push(`/contagem/execucoes/${ID}`)
  const client = new QueryClient()
  const invalidate = vi.spyOn(client, 'invalidateQueries')
  let api!: T
  mount(
    defineComponent({
      setup() {
        api = use()
        return () => h('div')
      },
    }),
    { global: { plugins: [router, [VueQueryPlugin, { queryClient: client }]] } },
  )
  return { api, invalidate }
}

afterEach(() => {
  vi.restoreAllMocks()
})

const SELF = '99999999-9999-4999-8999-999999999999'

describe('useAssignCard', () => {
  it('assigns a card, says when it was assumed, and tells the refusals', async () => {
    // Stock-Count 56 · cases 43 and 44
    const assign = vi
      .spyOn(stockCountService, 'assignCard')
      .mockResolvedValueOnce({ ...execution, groups: execution.groups.map((card) => (card.id === CARD.id ? { ...card, responsible: DAVI } : card)) })
      .mockResolvedValueOnce(execution)
      .mockRejectedValueOnce(new ApiError(409, 'CARD_ALREADY_SUBMITTED', 'x'))
      .mockRejectedValueOnce(new ApiError(422, 'CARD_RESPONSIBLE_INVALID', 'x'))
    const { api, invalidate } = await setup(useAssignCard)

    expect(await api.assign(ID, CARD, DAVI.id, SELF)).toBe('Cartão Bebidas do Salão atribuído a Davi Santos.')
    expect(assign).toHaveBeenCalledWith(ID, CARD.id, DAVI.id)
    expect(invalidate).toHaveBeenCalledWith({ queryKey: ['stock-count'] })

    expect(await api.assign(ID, CARD, SELF, SELF)).toBe('Você assumiu o cartão Bebidas do Salão.')

    expect(await api.assign(ID, CARD, DAVI.id, SELF)).toBeNull()
    expect(api.error.value).toBe('Este cartão já foi enviado. Para corrigir, peça a recontagem dos itens na conferência.')
    expect(await api.assign(ID, CARD, DAVI.id, SELF)).toBeNull()
    expect(api.error.value).toBe('Escolha um responsável ativo (administrador, estoquista ou cozinheiro).')
  })
})
