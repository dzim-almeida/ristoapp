import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { mount } from '@vue/test-utils'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { defineComponent, h } from 'vue'

import { ApiError } from '@/shared/api/errors'

import { executionInProgress, executionItem } from '../test-support/fixtures'
import { stockCountService } from '../service'
import { testRouter } from '../test-support/test-utils'
import { useExcludeItem } from './useExcludeItem'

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

describe('useExcludeItem', () => {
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
})
