import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { mount } from '@vue/test-utils'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { defineComponent, h } from 'vue'

import { routineDetail } from '../test-support/fixtures'
import { stockCountService } from '../service'
import { useSetRoutineStatus } from './useSetRoutineStatus'

function setup() {
  const client = new QueryClient()
  const invalidate = vi.spyOn(client, 'invalidateQueries')
  let api!: ReturnType<typeof useSetRoutineStatus>
  mount(
    defineComponent({
      setup() {
        api = useSetRoutineStatus()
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

describe('useSetRoutineStatus', () => {
  it('pauses and resumes', async () => {
    // Stock-Count 09 · case 31
    const patch = vi.spyOn(stockCountService, 'setRoutineStatus').mockResolvedValue(routineDetail())
    const { api, invalidate } = setup()
    const routine = routineDetail()

    expect(await api.setStatus(routine, 'paused')).toBe('Rotina pausada.')
    expect(await api.setStatus(routine, 'active')).toBe('Rotina retomada.')
    expect(patch.mock.calls).toEqual([
      [routine.id, 'paused'],
      [routine.id, 'active'],
    ])
    expect(invalidate).toHaveBeenCalledWith({ queryKey: ['stock-count'] })
  })

  it('keeps an error when the change fails', async () => {
    vi.spyOn(stockCountService, 'setRoutineStatus').mockRejectedValue(new Error('Network Error'))
    const { api } = setup()

    expect(await api.setStatus(routineDetail(), 'paused')).toBeNull()
    expect(api.error.value).toBe('Não foi possível mudar a situação da rotina. Tente novamente.')
  })
})
