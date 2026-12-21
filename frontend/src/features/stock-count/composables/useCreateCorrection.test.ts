import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount } from '@vue/test-utils'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { defineComponent, h } from 'vue'

import { ApiError } from '@/shared/api/errors'

import { executionInProgress, RESULT_ITEMS } from '../test-support/fixtures'
import { stockCountService } from '../service'
import { testRouter } from '../test-support/test-utils'
import { useCreateCorrection } from './useCreateCorrection'

const ID = executionInProgress().id
const CORRECTION = executionInProgress({ id: '6b7c8d9e-0f1a-4b2c-8d3e-4f5a6b7c8d9e', code: 'CT-0032', origin: 'correction', status: 'draft' })
const VALUES = { name: 'Correção — bebidas', itemIds: [RESULT_ITEMS[0]!.id], responsibleId: null, modality: 'blind' as const, instructions: '' }

async function setup() {
  const router = testRouter()
  await router.push(`/contagem/execucoes/${ID}/resultado`)
  let api!: ReturnType<typeof useCreateCorrection>
  mount(
    defineComponent({
      setup() {
        api = useCreateCorrection()
        return () => h('div')
      },
    }),
    { global: { plugins: [router, [VueQueryPlugin, { queryClient: new QueryClient() }]] } },
  )
  return { api, router }
}

afterEach(() => {
  vi.restoreAllMocks()
})

describe('useCreateCorrection', () => {
  it('creates the draft with the items and opens its progress', async () => {
    // Stock-Count 12 · case 20
    const create = vi.spyOn(stockCountService, 'createCorrection').mockResolvedValue(CORRECTION)
    const { api, router } = await setup()

    expect(await api.create(ID, VALUES)).toBe(true)
    await flushPromises()
    expect(create).toHaveBeenCalledWith(ID, { name: 'Correção — bebidas', item_ids: [RESULT_ITEMS[0]!.id], modality: 'blind', instructions: null, start: false })
    expect(router.currentRoute.value.params.executionId).toBe(CORRECTION.id)
    expect(router.options.history.state.notice).toBe('Contagem corretiva criada.')
  })

  it.each([
    [new ApiError(409, 'ALREADY_CORRECTED', 'Esta contagem já foi corrigida por CT-0032.'), 'Esta contagem já foi corrigida por CT-0032.'],
    [new ApiError(409, 'CORRECTION_NOT_ALLOWED', 'x'), 'Só uma contagem concluída pode ser corrigida.'],
    [new ApiError(422, 'SELECTION_INVALID', 'x'), 'Algum item da seleção não existe ou está inativo.'],
    [new ApiError(422, 'SELECTION_EMPTY', 'x'), 'Nenhum insumo ativo na seleção.'],
    [new ApiError(422, 'VALIDATION_ERROR', 'x'), 'Dê um nome à contagem, com até 80 caracteres.'],
    [new Error('Network Error'), 'Não foi possível criar a contagem corretiva. Tente novamente.'],
  ])('keeps the dialog with the message (%s)', async (error, message) => {
    // Stock-Count 12 · case 21
    vi.spyOn(stockCountService, 'createCorrection').mockRejectedValue(error)
    const { api, router } = await setup()

    expect(await api.create(ID, VALUES)).toBe(false)
    expect(api.error.value).toBe(message)
    expect(router.currentRoute.value.name).toBe('contagem-resultado')
  })
})
