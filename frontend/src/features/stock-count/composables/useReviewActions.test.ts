import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount } from '@vue/test-utils'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { defineComponent, h } from 'vue'

import { ApiError } from '@/shared/api/errors'

import { DAVI, executionInProgress, executionItem } from '../fixtures'
import { stockCountService } from '../service'
import { testRouter } from '../test-utils'
import { useExcludeItem } from './useExcludeItem'
import { useRequestRecount } from './useRequestRecount'
import { useValidateExecution } from './useValidateExecution'

const ID = executionInProgress().id
const ITEM = executionItem()
const BODY = { purchases_attested: true, causes: [], accepted_surpluses: [], found_labels: [] }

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

describe('review actions', () => {
  it('excludes with the version read just before, and tells a conflict', async () => {
    // Stock-Count 11 · case 24
    vi.spyOn(stockCountService, 'getExecutionItem').mockResolvedValue(ITEM)
    const exclude = vi
      .spyOn(stockCountService, 'excludeItem')
      .mockResolvedValueOnce(executionItem({ status: 'excluded' }))
      .mockRejectedValueOnce(new ApiError(409, 'ITEM_VERSION_CONFLICT', 'x'))
    const { api, invalidate } = await setup(useExcludeItem)

    expect(await api.exclude(ID, ITEM.id, 'Garrafa quebrada.')).toBe('Item excluído.')
    expect(exclude).toHaveBeenCalledWith(ID, ITEM.id, { version: ITEM.version, reason: 'Garrafa quebrada.' })
    expect(invalidate).toHaveBeenCalledWith({ queryKey: ['stock-count'] })
    expect(await api.exclude(ID, ITEM.id, 'Garrafa quebrada.')).toBeNull()
    expect(api.error.value).toBe('Este item foi alterado. Recarregamos o resultado; confira e tente de novo.')
  })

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

  it('validates and goes to the result with the notice', async () => {
    // Stock-Count 11 · case 26
    vi.spyOn(stockCountService, 'validateExecution').mockResolvedValue(executionInProgress({ status: 'completed' }))
    const { api, router } = await setup(useValidateExecution)

    expect(await api.validate(ID, BODY)).toBe(true)
    await flushPromises()
    expect(router.currentRoute.value.name).toBe('contagem-resultado')
    expect(router.options.history.state.notice).toBe('Contagem validada. O estoque foi baixado.')
  })

  it.each([
    [new ApiError(409, 'SURPLUS_WITHOUT_COST', 'x', {}, [{ field: 'items', message: 'Molho de Pimenta Artesanal' }]), 'Há sobra em insumo sem custo médio. Lance a Entrada antes de validar.'],
    [new ApiError(409, 'COUNT_BALANCE_NEGATIVE', 'x', {}, [{ field: 'items', message: 'Molho de Pimenta Artesanal' }]), 'A baixa deixaria o estoque negativo. Peça a recontagem dos insumos.'],
    [new ApiError(422, 'ITEMS_PENDING', 'x'), 'Há itens sem medição. Conte todos ou peça ao administrador para excluir.'],
    [new ApiError(422, 'PENDING_ITEM_INVALID', 'Resolução informada para um item ou etiqueta que não faz parte desta contagem.'), 'Resolução informada para um item ou etiqueta que não faz parte desta contagem.'],
    [new ApiError(409, 'ALREADY_CORRECTED', 'Esta contagem já foi corrigida por CT-0032.'), 'Esta contagem já foi corrigida por CT-0032.'],
    [new Error('Network Error'), 'Não foi possível validar agora. Tente novamente.'],
  ])('keeps the message of a refused validation in the dialog (%s)', async (error, message) => {
    // Stock-Count 11 · case 27, Stock-Count 19 · case 21
    vi.spyOn(stockCountService, 'validateExecution').mockRejectedValue(error)
    const { api, router } = await setup(useValidateExecution)

    expect(await api.validate(ID, BODY)).toBe(false)
    expect(api.error.value).toBe(message)
    expect(router.currentRoute.value.name).toBe('contagem-conferencia')
    if (error instanceof ApiError && ['SURPLUS_WITHOUT_COST', 'COUNT_BALANCE_NEGATIVE'].includes(error.code)) {
      expect(api.refusedNames.value).toEqual(['Molho de Pimenta Artesanal'])
    }
  })

  it('sends the closing day, and says a refused day and reads the execution again', async () => {
    // Stock-Count 32 · case 7
    const validate = vi
      .spyOn(stockCountService, 'validateExecution')
      .mockRejectedValueOnce(new ApiError(422, 'COUNT_CLOSING_DAY_INVALID', 'Escolha o dia que esta contagem fecha.'))
    const { api, invalidate } = await setup(useValidateExecution)

    expect(await api.validate(ID, { ...BODY, closing_day: '2026-11-23' })).toBe(false)
    expect(validate).toHaveBeenCalledWith(ID, expect.objectContaining({ closing_day: '2026-11-23' }))
    expect(api.error.value).toBe('Escolha o dia que esta contagem fecha.')
    expect(invalidate).toHaveBeenCalled()
  })

  it('turns a new pending into F06 and the purchases into the error of the box', async () => {
    // Stock-Count 19 · case 16
    vi.spyOn(stockCountService, 'validateExecution')
      .mockRejectedValueOnce(new ApiError(409, 'VALIDATION_PENDINGS', 'x', {}, [{ field: 'recount', message: 'Batata Inglesa' }]))
      .mockRejectedValueOnce(new ApiError(422, 'PURCHASES_NOT_ATTESTED', 'Confirme que todas as compras da janela estão lançadas.'))
    const { api, invalidate } = await setup(useValidateExecution)

    expect(await api.validate(ID, BODY)).toBe(false)
    expect(api.newPendings.value).toEqual([{ kind: 'recount', name: 'Batata Inglesa' }])
    expect(api.error.value).toBeNull()
    expect(invalidate).toHaveBeenCalled()

    expect(await api.validate(ID, { ...BODY, purchases_attested: false })).toBe(false)
    expect(api.newPendings.value).toBeNull()
    expect(api.purchasesError.value).toBe('Confirme que todas as compras da janela estão lançadas.')
    expect(api.error.value).toBeNull()
  })
})
