import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount } from '@vue/test-utils'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { defineComponent, h } from 'vue'

import { ApiError } from '@/shared/api/errors'

import { DAVI, executionInProgress } from '../fixtures'
import { stockCountService } from '../service'
import { testRouter } from '../test-utils'
import { useAssignExecution } from './useAssignExecution'
import { useCancelExecution } from './useCancelExecution'
import { useStartExecution } from './useStartExecution'
import { useSubmitExecution } from './useSubmitExecution'

const ID = executionInProgress().id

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
  return { api, router, invalidate }
}

afterEach(() => {
  vi.restoreAllMocks()
})

describe('execution actions', () => {
  it('submits, and opens the pending dialog or tells why it cannot', async () => {
    // Stock-Count 10 · case 29
    const submit = vi
      .spyOn(stockCountService, 'submitExecution')
      .mockResolvedValueOnce(executionInProgress({ status: 'awaiting_validation' }))
      .mockRejectedValueOnce(new ApiError(422, 'ITEMS_PENDING', 'x'))
      .mockRejectedValueOnce(new ApiError(422, 'ALL_ITEMS_EXCLUDED', 'x'))
    const { api, invalidate } = await setup(useSubmitExecution)

    expect(await api.submit(ID)).toBe('Contagem enviada.')
    expect(invalidate).toHaveBeenCalledWith({ queryKey: ['stock-count'] })

    expect(await api.submit(ID)).toBeNull()
    expect(api.pendingDialog.value).toBe(true)
    expect(api.error.value).toBeNull()

    expect(await api.submit(ID)).toBeNull()
    expect(api.error.value).toBe('Todos os itens foram excluídos. Cancele a contagem.')
    expect(submit).toHaveBeenCalledTimes(3)
  })

  it('sends the closing day, and says a refused day and reads the execution again', async () => {
    // Stock-Count 32 · case 4
    const submit = vi
      .spyOn(stockCountService, 'submitExecution')
      .mockResolvedValueOnce(executionInProgress({ status: 'awaiting_validation', closing_day: '2026-11-23' }))
      .mockRejectedValueOnce(new ApiError(422, 'COUNT_CLOSING_DAY_INVALID', 'Escolha o dia que esta contagem fecha.'))
    const { api, invalidate } = await setup(useSubmitExecution)

    expect(await api.submit(ID, '2026-11-23')).toBe('Contagem enviada.')
    expect(submit).toHaveBeenLastCalledWith(ID, '2026-11-23')

    invalidate.mockClear()
    expect(await api.submit(ID, '2026-11-20')).toBeNull()
    expect(api.error.value).toBe('Escolha o dia que esta contagem fecha.')
    expect(api.code.value).toBe('COUNT_CLOSING_DAY_INVALID')
    expect(invalidate).toHaveBeenCalledWith({ queryKey: ['stock-count'] })
  })

  it('assigns, and tells an inactive responsible', async () => {
    // Stock-Count 10 · case 30
    const assign = vi
      .spyOn(stockCountService, 'assignExecution')
      .mockResolvedValueOnce(executionInProgress({ responsible: DAVI }))
      .mockRejectedValueOnce(new ApiError(422, 'RESPONSIBLE_INVALID', 'x'))
    const { api } = await setup(useAssignExecution)

    expect(await api.assign(ID, DAVI.id)).toBe('Responsável atualizado.')
    expect(assign).toHaveBeenCalledWith(ID, DAVI.id)
    expect(await api.assign(ID, DAVI.id)).toBeNull()
    expect(api.error.value).toBe('Escolha um administrador ou estoquista ativo.')
  })

  it('cancels and goes to the overview; refuses with the message', async () => {
    // Stock-Count 10 · case 31
    vi.spyOn(stockCountService, 'cancelExecution')
      .mockResolvedValueOnce(executionInProgress({ status: 'cancelled' }))
      .mockRejectedValueOnce(new ApiError(403, 'EXECUTION_ACTION_FORBIDDEN', 'x'))
    const { api, router } = await setup(useCancelExecution)

    expect(await api.cancel(ID, 'Contagem aberta por engano.')).toBe(true)
    await flushPromises()
    expect(router.currentRoute.value.name).toBe('contagem-visao-geral')
    expect(router.options.history.state.notice).toBe('Contagem cancelada.')

    expect(await api.cancel(ID, 'Contagem aberta por engano.')).toBe(false)
    expect(api.error.value).toBe('Você não pode cancelar esta contagem.')
  })

  it('starts a draft, and keeps the text of the server for a state error', async () => {
    vi.spyOn(stockCountService, 'startExecution')
      .mockResolvedValueOnce(executionInProgress())
      .mockRejectedValueOnce(new ApiError(409, 'EXECUTION_STATUS_INVALID', 'Esta contagem está Cancelada e não aceita esta ação.'))
    const { api } = await setup(useStartExecution)

    expect(await api.start(ID)).toBe('Contagem iniciada.')
    expect(await api.start(ID)).toBeNull()
    expect(api.error.value).toBe('Esta contagem está Cancelada e não aceita esta ação.')
  })
})
