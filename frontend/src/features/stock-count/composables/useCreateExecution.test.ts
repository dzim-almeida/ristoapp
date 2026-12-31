import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount } from '@vue/test-utils'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { defineComponent, h } from 'vue'

import { ApiError } from '@/shared/api/errors'

import { CARLA, executionDetail, ITEM_GROUP_OPTIONS, RESPONSIBLES } from '../test-support/fixtures'
import type { NewCountFormOutput } from '../schemas/new-count-form.schema'
import { stockCountService } from '../service'
import { testRouter } from '../test-support/test-utils'
import { useCreateExecution } from './useCreateExecution'

const GROUP_A = ITEM_GROUP_OPTIONS[0]!.id
const GROUP_B = ITEM_GROUP_OPTIONS[1]!.id
const COOK = RESPONSIBLES.find((person) => person.role === 'cook')!

const VALUES: NewCountFormOutput = {
  name: 'Câmara fria — sexta',
  scope: 'item_groups',
  itemGroupIds: [GROUP_A, GROUP_B],
  itemIds: [],
  responsibleId: CARLA.id,
  cardResponsibles: { [GROUP_B]: COOK.id, [GROUP_A]: CARLA.id },
  modality: 'open',
  instructions: ' Contar o mezanino ',
}

async function setup() {
  const router = testRouter()
  await router.push('/contagem/nova')
  let api!: ReturnType<typeof useCreateExecution>
  mount(
    defineComponent({
      setup() {
        api = useCreateExecution()
        return () => h('div')
      },
    }),
    { global: { plugins: [router, [VueQueryPlugin, { queryClient: new QueryClient() }]] } },
  )
  return { router, api }
}

afterEach(() => {
  vi.restoreAllMocks()
})

describe('useCreateExecution', () => {
  it('saves a draft or starts, and opens the progress', async () => {
    // Stock-Count 55 · cases 26 and 27
    const create = vi.spyOn(stockCountService, 'createExecution').mockResolvedValue(executionDetail())
    const { router, api } = await setup()

    // Only the card that differs from the count's responsible goes in `cards`
    expect(await api.create(VALUES, false, true, [GROUP_A, GROUP_B], CARLA.id)).toBe(true)
    expect(create).toHaveBeenLastCalledWith({
      scope: 'item_groups',
      item_group_ids: [GROUP_A, GROUP_B],
      name: 'Câmara fria — sexta',
      responsible_id: CARLA.id,
      modality: 'open',
      instructions: 'Contar o mezanino',
      cards: [{ item_group_id: GROUP_B, responsible_id: COOK.id }],
      start: false,
    })
    await flushPromises()
    expect(router.currentRoute.value.name).toBe('contagem-execucao')

    await api.create(VALUES, true, false, [GROUP_A, GROUP_B], 'stockist-id')
    // The stockist sends neither responsible, modality nor cards (D4)
    expect(create).toHaveBeenLastCalledWith(expect.objectContaining({ responsible_id: null, modality: null, start: true, cards: undefined }))
  })

  it('translates the errors of the API', async () => {
    // Stock-Count 09 · case 37
    const create = vi.spyOn(stockCountService, 'createExecution')
    const { router, api } = await setup()
    const fail = async (error: Error) => {
      create.mockRejectedValueOnce(error)
      expect(await api.create(VALUES, true, true)).toBe(false)
    }

    await fail(new ApiError(422, 'SELECTION_EMPTY', 'x'))
    expect(api.selectionError.value).toBe('Nenhum insumo para contar na seleção. Escolha outro grupo ou insumo.')
    await fail(new ApiError(422, 'SELECTION_TOO_LARGE', 'x'))
    expect(api.selectionError.value).toBe('A seleção passa de 1.000 insumos. Divida em mais de uma contagem.')
    await fail(new ApiError(422, 'SELECTION_INVALID', 'x', {}, [{ field: 'item_group_ids', message: 'x' }]))
    expect(api.selectionError.value).toBe('Algum grupo escolhido não existe mais. Atualize a página e escolha de novo.')
    await fail(new ApiError(422, 'SELECTION_INVALID', 'x', {}, [{ field: 'item_ids', message: 'x' }]))
    expect(api.selectionError.value).toBe('Algum insumo da seleção não existe ou está inativo.')
    await fail(new ApiError(422, 'SELECTION_INVALID', 'x', {}, [{ field: 'cards', message: 'x' }]))
    expect(api.cardsError.value).toBe('Os grupos desta contagem mudaram desde a prévia. Confira os responsáveis e tente de novo.')
    expect(api.previewStale.value).toBe(true)
    await fail(new ApiError(422, 'CARD_RESPONSIBLE_INVALID', 'x'))
    expect(api.cardsError.value).toBe('Escolha um responsável ativo para cada grupo (administrador, estoquista ou cozinheiro).')
    await fail(new ApiError(422, 'CARD_RESPONSIBLE_REQUIRED', 'x', {}, [{ field: null, message: 'Bebidas do Salão' }]))
    expect(api.cardsError.value).toBe('Escolha um responsável para: Bebidas do Salão.')
    // Case 29: the name field gets the refusal of the server
    await fail(new ApiError(422, 'VALIDATION_ERROR', 'x', { name: 'x' }, [{ field: 'name', message: 'x' }]))
    expect(api.nameError.value).toBe('Dê um nome à contagem, com até 80 caracteres.')
    await fail(new ApiError(422, 'RESPONSIBLE_INVALID', 'x'))
    expect(api.responsibleError.value).toBe('Escolha um responsável ativo (administrador ou estoquista).')
    await fail(new ApiError(403, 'EXECUTION_ACTION_FORBIDDEN', 'x'))
    expect(api.alert.value).toBe('Você não pode fazer esta ação.')
    // A closing already open is no network problem: the server message names the count (pending item 7)
    await fail(new ApiError(409, 'CLOSING_ALREADY_OPEN', 'Já há um fechamento em andamento (CT-0007). Termine ou cancele antes de iniciar outro.'))
    expect(api.alert.value).toBe('Já há um fechamento em andamento (CT-0007). Termine ou cancele antes de iniciar outro.')
    expect(api.saveFailed.value).toBe(false)
    await fail(new Error('Network Error'))
    expect(api.saveFailed.value).toBe(true)
    expect(router.currentRoute.value.name).toBe('contagem-nova')
  })

  it('shows the message of the spec when no item group counts in the CMV', async () => {
    // Stock-Count 37 · case 07
    vi.spyOn(stockCountService, 'createExecution').mockRejectedValue(new ApiError(422, 'COUNT_NO_CMV_GROUPS', 'x'))
    const { api } = await setup()

    expect(await api.create({ ...VALUES, scope: 'all', itemGroupIds: [] }, true, true)).toBe(false)
    expect(api.selectionError.value).toBe(
      'Nenhum grupo de insumos conta no CMV. Marque "Conta no CMV" em ao menos um grupo para fazer a contagem completa.',
    )
  })

  it('names the inactive items with balance on an empty count of every item', async () => {
    // Stock-Count 26 · case 10
    vi.spyOn(stockCountService, 'createExecution').mockRejectedValue(new ApiError(422, 'SELECTION_EMPTY', 'x'))
    const { api } = await setup()

    expect(await api.create({ ...VALUES, scope: 'all', itemGroupIds: [] }, true, true)).toBe(false)
    expect(api.selectionError.value).toBe('Os grupos que contam no CMV não têm insumos ativos, nem inativos com saldo.')
  })
})
