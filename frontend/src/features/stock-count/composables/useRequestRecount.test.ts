import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount } from '@vue/test-utils'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { defineComponent, h, ref } from 'vue'

import { ApiError } from '@/shared/api/errors'

import { DAVI, executionInProgress, executionItem } from '../test-support/fixtures'
import { stockCountService } from '../service'
import { testRouter } from '../test-support/test-utils'
import { useRequestRecount } from './useRequestRecount'

const ID = executionInProgress().id
const ITEM = executionItem()

async function setup<T>(use: () => T) {
  const router = testRouter()
  await router.push(`/contagem/execucoes/${ID}/conferencia`)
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
  return { api, router, invalidate }
}

afterEach(() => {
  vi.restoreAllMocks()
})

describe('useRequestRecount', () => {
  it('asks a recount and goes to the progress; tells each refusal', async () => {
    // Stock-Count 11 · case 25
    vi.spyOn(stockCountService, 'getExecutionItem').mockResolvedValue(ITEM)
    const recount = vi
      .spyOn(stockCountService, 'requestRecount')
      .mockResolvedValueOnce(ITEM)
      .mockRejectedValueOnce(new ApiError(409, 'RECOUNT_NOT_ALLOWED', 'x'))
      .mockRejectedValueOnce(new ApiError(422, 'RECOUNT_RESPONSIBLE_INVALID', 'x'))
    const { api, router } = await setup(useRequestRecount)

    expect(await api.recount(ID, ITEM.id, 'Diferença grande demais.', DAVI.id, DAVI.name)).toBe(true)
    await flushPromises()
    expect(recount).toHaveBeenCalledWith(ID, ITEM.id, { version: ITEM.version, reason: 'Diferença grande demais.', responsible_id: DAVI.id })
    expect(router.currentRoute.value.name).toBe('contagem-execucao')
    expect(router.options.history.state.notice).toBe('Recontagem pedida. A contagem voltou para Davi Santos.')

    expect(await api.recount(ID, ITEM.id, 'Diferença grande demais.', null, 'Marcos Silva')).toBe(false)
    expect(recount).toHaveBeenLastCalledWith(ID, ITEM.id, { version: ITEM.version, reason: 'Diferença grande demais.' })
    expect(api.error.value).toBe('Este item não pode ser recontado agora.')
    await api.recount(ID, ITEM.id, 'Diferença grande demais.', DAVI.id, DAVI.name)
    expect(api.error.value).toBe('Escolha um administrador ou estoquista ativo.')
  })

  it('tells the cards that went back, by name, when the count has cards (Stock-Count 58 · case 13)', async () => {
    vi.spyOn(stockCountService, 'getExecutionItem').mockResolvedValue(ITEM)
    const batch = vi.spyOn(stockCountService, 'requestRecountBatch').mockResolvedValue([ITEM, ITEM, ITEM])
    const { api, router } = await setup(() => useRequestRecount(true))
    const ids = [ITEM.id, ITEM.id, ITEM.id]

    // Keeping the responsible of each card: no responsible_id, "voltaram para os responsáveis"
    expect(await api.batch.recount(ID, ids, 'Diferença grande demais.', null, null, ['Laticínios', 'Hortifruti'])).toBe(true)
    await flushPromises()
    expect(batch).toHaveBeenLastCalledWith(ID, { items: ids.map((item_id) => ({ item_id, version: ITEM.version })), reason: 'Diferença grande demais.' })
    expect(router.options.history.state.notice).toBe('Recontagem de 3 itens pedida. Os cartões Laticínios e Hortifruti voltaram para os responsáveis.')

    // Giving the cards to someone
    await router.push(`/contagem/execucoes/${ID}/conferencia`)
    expect(await api.batch.recount(ID, [ITEM.id], 'Diferença grande demais.', DAVI.id, DAVI.name, ['Laticínios'])).toBe(true)
    await flushPromises()
    expect(batch).toHaveBeenLastCalledWith(ID, { items: [{ item_id: ITEM.id, version: ITEM.version }], reason: 'Diferença grande demais.', responsible_id: DAVI.id })
    expect(router.options.history.state.notice).toBe('Recontagem de 1 item pedida. O cartão Laticínios voltou para Davi Santos.')
  })

  it('keeps the text of before the cards on a count without them', async () => {
    vi.spyOn(stockCountService, 'getExecutionItem').mockResolvedValue(ITEM)
    vi.spyOn(stockCountService, 'requestRecountBatch').mockResolvedValue([ITEM, ITEM])
    const { api, router } = await setup(useRequestRecount)
    expect(await api.batch.recount(ID, [ITEM.id, ITEM.id], 'Diferença grande demais.', null, 'Marcos Silva')).toBe(true)
    await flushPromises()
    expect(router.options.history.state.notice).toBe('Recontagem de 2 itens pedida. A contagem voltou para Marcos Silva.')
  })

  it('says who can be chosen as responsible, by the rule of the count (Stock-Count 58 · case 13)', async () => {
    vi.spyOn(stockCountService, 'getExecutionItem').mockResolvedValue(ITEM)
    vi.spyOn(stockCountService, 'requestRecountBatch').mockRejectedValue(new ApiError(422, 'RECOUNT_RESPONSIBLE_INVALID', 'x'))
    const withCards = await setup(() => useRequestRecount(true))
    expect(await withCards.api.batch.recount(ID, [ITEM.id], 'Diferença grande demais.', DAVI.id, DAVI.name, ['Laticínios'])).toBe(false)
    expect(withCards.api.batch.error.value).toBe('Escolha um responsável ativo (administrador, estoquista ou cozinheiro).')

    // The rule follows the count when it loads after the composable
    const loaded = ref(false)
    const late = await setup(() => useRequestRecount(loaded))
    loaded.value = true
    expect(await late.api.batch.recount(ID, [ITEM.id], 'Diferença grande demais.', DAVI.id, DAVI.name, ['Laticínios'])).toBe(false)
    expect(late.api.batch.error.value).toBe('Escolha um responsável ativo (administrador, estoquista ou cozinheiro).')

    const withoutCards = await setup(useRequestRecount)
    expect(await withoutCards.api.batch.recount(ID, [ITEM.id], 'Diferença grande demais.', DAVI.id, DAVI.name)).toBe(false)
    expect(withoutCards.api.batch.error.value).toBe('Escolha um administrador ou estoquista ativo.')
  })
})
