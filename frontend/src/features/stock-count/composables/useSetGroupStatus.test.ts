import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount } from '@vue/test-utils'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { defineComponent, h } from 'vue'

import { GROUPS, group } from '../test-support/fixtures'
import { stockCountService } from '../service'
import { useSetGroupStatus } from './useSetGroupStatus'

function setup() {
  const client = new QueryClient()
  const invalidate = vi.spyOn(client, 'invalidateQueries')
  let api!: ReturnType<typeof useSetGroupStatus>
  mount(
    defineComponent({
      setup() {
        api = useSetGroupStatus()
        return () => h('div')
      },
    }),
    { global: { plugins: [[VueQueryPlugin, { queryClient: client }]] } },
  )
  return { api, invalidate }
}

afterEach(() => {
  vi.restoreAllMocks()
})

describe('useSetGroupStatus', () => {
  it('inactivates and reactivates, refreshes the stock-count data and says so', async () => {
    // Stock-Count 08 · case 10
    const patch = vi.spyOn(stockCountService, 'setGroupStatus').mockResolvedValue(group({ is_active: false }))
    const { api, invalidate } = setup()

    expect(await api.setStatus(GROUPS[0]!, false)).toBe('Grupo inativado.')
    patch.mockResolvedValue(group())
    expect(await api.setStatus(GROUPS[4]!, true)).toBe('Grupo reativado.')
    await flushPromises()

    expect(patch).toHaveBeenNthCalledWith(1, GROUPS[0]!.id, false)
    expect(patch).toHaveBeenNthCalledWith(2, GROUPS[4]!.id, true)
    expect(invalidate).toHaveBeenCalledWith({ queryKey: ['stock-count'] })
  })

  it('returns the error message when it fails', async () => {
    vi.spyOn(stockCountService, 'setGroupStatus').mockRejectedValue(new Error('network'))
    const { api } = setup()

    expect(await api.setStatus(GROUPS[0]!, false)).toBeNull()
    expect(api.error.value).toBe('Não foi possível mudar a situação do grupo. Tente novamente.')
  })
})
