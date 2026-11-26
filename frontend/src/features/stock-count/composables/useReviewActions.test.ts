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
const BODY = { accepted_moved_item_ids: [], causes: [] }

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
    expect(router.options.history.state.notice).toBe('Contagem validada.')
  })

  it.each([
    [new ApiError(409, 'MOVED_ITEMS_NOT_ACKNOWLEDGED', 'x', {}, [{ field: 'accepted_moved_item_ids', message: 'Vodka Importada 1 L' }]), 'Há itens com movimento durante a contagem. Aceite-os ou peça recontagem.'],
    [new ApiError(422, 'ITEMS_PENDING', 'x'), 'Há itens sem medição. Conte todos ou peça ao administrador para excluir.'],
    [new ApiError(409, 'ALREADY_CORRECTED', 'Esta contagem já foi corrigida por CT-0032.'), 'Esta contagem já foi corrigida por CT-0032.'],
    [new Error('Network Error'), 'Não foi possível validar agora. Tente novamente.'],
  ])('keeps the message of a refused validation in the dialog (%s)', async (error, message) => {
    // Stock-Count 11 · case 27
    vi.spyOn(stockCountService, 'validateExecution').mockRejectedValue(error)
    const { api, router } = await setup(useValidateExecution)

    expect(await api.validate(ID, BODY)).toBe(false)
    expect(api.error.value).toBe(message)
    expect(router.currentRoute.value.name).toBe('contagem-conferencia')
    if (error instanceof ApiError && error.code === 'MOVED_ITEMS_NOT_ACKNOWLEDGED') expect(api.refusedNames.value).toEqual(['Vodka Importada 1 L'])
  })
})
