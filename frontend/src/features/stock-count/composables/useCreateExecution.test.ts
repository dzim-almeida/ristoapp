import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount } from '@vue/test-utils'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { defineComponent, h } from 'vue'

import { ApiError } from '@/shared/api/errors'

import { CARLA, executionDetail, GROUP_OPTIONS } from '../test-support/fixtures'
import type { AdHocFormOutput } from '../schemas/ad-hoc-form.schema'
import { stockCountService } from '../service'
import { testRouter } from '../test-support/test-utils'
import { useCreateExecution } from './useCreateExecution'

const VALUES: AdHocFormOutput = {
  scope: 'groups',
  categoryIds: [],
  groupIds: [GROUP_OPTIONS[0]!.id],
  itemIds: [],
  responsibleId: CARLA.id,
  modality: 'open',
  instructions: ' Contar o mezanino ',
}

async function setup() {
  const router = testRouter()
  await router.push('/contagem/avulsa')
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
    // Stock-Count 09 · case 36
    const create = vi.spyOn(stockCountService, 'createExecution').mockResolvedValue(executionDetail())
    const { router, api } = await setup()

    expect(await api.create(VALUES, false, true)).toBe(true)
    expect(create).toHaveBeenLastCalledWith({
      scope: 'groups',
      group_ids: [GROUP_OPTIONS[0]!.id],
      responsible_id: CARLA.id,
      modality: 'open',
      instructions: 'Contar o mezanino',
      start: false,
    })
    await flushPromises()
    expect(router.currentRoute.value.name).toBe('contagem-execucao')

    await api.create(VALUES, true, false)
    // The stockist sends neither responsible nor modality (D4)
    expect(create).toHaveBeenLastCalledWith(expect.objectContaining({ responsible_id: null, modality: null, start: true }))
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
    expect(api.selectionError.value).toBe('Nenhum insumo ativo na seleção. Escolha outro grupo, categoria ou item.')
    await fail(new ApiError(422, 'SELECTION_TOO_LARGE', 'x'))
    expect(api.selectionError.value).toBe('A seleção passa de 1.000 insumos. Divida em mais de uma contagem.')
    await fail(new ApiError(422, 'SELECTION_INVALID', 'x'))
    expect(api.selectionError.value).toBe('Algum item da seleção não existe ou está inativo.')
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
    expect(router.currentRoute.value.name).toBe('contagem-avulsa')
  })

  it('shows the message of the spec when no item group counts in the CMV', async () => {
    // Stock-Count 37 · case 07
    vi.spyOn(stockCountService, 'createExecution').mockRejectedValue(new ApiError(422, 'COUNT_NO_CMV_GROUPS', 'x'))
    const { api } = await setup()

    expect(await api.create({ ...VALUES, scope: 'all', groupIds: [] }, true, true)).toBe(false)
    expect(api.selectionError.value).toBe(
      'Nenhum grupo de insumos conta no CMV. Marque "Conta no CMV" em ao menos um grupo para fazer a contagem completa.',
    )
  })

  it('names the inactive items with balance on an empty count of every item', async () => {
    // Stock-Count 26 · case 10
    vi.spyOn(stockCountService, 'createExecution').mockRejectedValue(new ApiError(422, 'SELECTION_EMPTY', 'x'))
    const { api } = await setup()

    expect(await api.create({ ...VALUES, scope: 'all', groupIds: [] }, true, true)).toBe(false)
    expect(api.selectionError.value).toBe('Os grupos que contam no CMV não têm insumos ativos, nem inativos com saldo.')
  })
})
