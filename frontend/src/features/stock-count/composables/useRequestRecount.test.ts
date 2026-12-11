import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount } from '@vue/test-utils'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { defineComponent, h } from 'vue'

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
})
