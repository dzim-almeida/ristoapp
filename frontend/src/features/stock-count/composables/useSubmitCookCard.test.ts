import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { mount } from '@vue/test-utils'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { defineComponent, h } from 'vue'

import { ApiError } from '@/shared/api/errors'

import { stockCountKeys } from '../constants'
import { stockCountService } from '../service'
import { cookCard, cookExecution } from '../test-support/fixtures'
import { useSubmitCookCard } from './useSubmitCookCard'

const detail = cookExecution()
const CARD = { id: cookCard().id, name: cookCard().name }

function setup() {
  const client = new QueryClient()
  const invalidate = vi.spyOn(client, 'invalidateQueries')
  let api!: ReturnType<typeof useSubmitCookCard>
  mount(
    defineComponent({
      setup() {
        api = useSubmitCookCard()
        return () => h('div')
      },
    }),
    { global: { plugins: [[VueQueryPlugin, { queryClient: client }]] } },
  )
  return { api, client, invalidate }
}

afterEach(() => vi.restoreAllMocks())

describe('useSubmitCookCard', () => {
  it('sends the card and puts the answer in the cache of the detail', async () => {
    const sent = cookExecution({ cards: [cookCard({ submitted_at: '2026-11-24T13:30:00Z', submitted_by_name: 'Rafael Souza' })] })
    const submit = vi.spyOn(stockCountService, 'submitCookCard').mockResolvedValue(sent)
    const { api, client } = setup()

    expect(await api.submit(detail.id, CARD)).toBe('Cartão Bebidas do Salão enviado.')
    expect(submit).toHaveBeenCalledWith(detail.id, CARD.id)
    expect(client.getQueryData(stockCountKeys.cookExecution(detail.id))).toEqual(sent)
  })

  it('opens the pending dialog with the names of the server', async () => {
    vi.spyOn(stockCountService, 'submitCookCard').mockRejectedValue(new ApiError(422, 'ITEMS_PENDING', 'x', {}, [{ field: 'items', message: 'Cerveja Lager' }]))
    const { api } = setup()

    expect(await api.submit(detail.id, CARD)).toBeNull()
    expect(api.pendingDialog.value).toBe(true)
    expect(api.pendingNames.value).toEqual(['Cerveja Lager'])
    expect(api.error.value).toBeNull()
  })

  it('says the card is not his any more, and reads the list again (Stock-Count 57 · case 26)', async () => {
    vi.spyOn(stockCountService, 'submitCookCard')
      .mockRejectedValueOnce(new ApiError(403, 'CARD_NOT_YOURS', 'x'))
      .mockRejectedValueOnce(new ApiError(404, 'CARD_NOT_FOUND', 'x'))
      .mockRejectedValueOnce(new ApiError(409, 'EXECUTION_STATUS_INVALID', 'x'))
    const { api, invalidate } = setup()

    expect(await api.submit(detail.id, CARD)).toBeNull()
    expect(api.notYours.value).toBe(true)
    expect(api.error.value).toBeNull()
    expect(invalidate).toHaveBeenCalledWith({ queryKey: stockCountKeys.cookExecutions })

    expect(await api.submit(detail.id, CARD)).toBeNull()
    expect(api.notYours.value).toBe(true)

    expect(await api.submit(detail.id, CARD)).toBeNull()
    expect(api.notYours.value).toBe(false)
    expect(api.error.value).toBe('A contagem mudou de situação. Atualize a página.')
  })
})
