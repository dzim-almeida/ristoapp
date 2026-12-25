import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { mount } from '@vue/test-utils'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { defineComponent, h } from 'vue'

import { ApiError } from '@/shared/api/errors'

import { stockCountService } from '../service'
import { executionInProgress } from '../test-support/fixtures'
import { testRouter } from '../test-support/test-utils'
import { useSubmitCard } from './useSubmitCard'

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

describe('useSubmitCard', () => {
  it('sends the card, opens the pending dialog with the names of the server, or tells why it cannot', async () => {
    // Stock-Count 56 · case 45
    const submit = vi
      .spyOn(stockCountService, 'submitCard')
      .mockResolvedValueOnce(execution)
      .mockRejectedValueOnce(new ApiError(422, 'ITEMS_PENDING', 'x', {}, [{ field: 'items', message: 'Cerveja Lager' }, { field: 'items', message: 'Água' }]))
      .mockRejectedValueOnce(new ApiError(403, 'CARD_NOT_YOURS', 'Este cartão é de Carla Lima.'))
      .mockRejectedValueOnce(new ApiError(404, 'CARD_NOT_FOUND', 'x'))
    const { api, invalidate } = await setup(useSubmitCard)

    expect(await api.submit(ID, CARD)).toBe('Cartão Bebidas do Salão enviado.')
    expect(submit).toHaveBeenCalledWith(ID, CARD.id)
    expect(invalidate).toHaveBeenCalledWith({ queryKey: ['stock-count'] })

    expect(await api.submit(ID, CARD)).toBeNull()
    expect(api.pendingDialog.value).toBe(true)
    expect(api.pendingNames.value).toEqual(['Cerveja Lager', 'Água'])
    expect(api.error.value).toBeNull()

    expect(await api.submit(ID, CARD)).toBeNull()
    expect(api.pendingDialog.value).toBe(false)
    expect(api.error.value).toBe('Este cartão é de Carla Lima.')

    expect(await api.submit(ID, CARD)).toBeNull()
    expect(api.error.value).toBe('Este cartão não existe mais nesta contagem. Atualize a página.')
  })
})
