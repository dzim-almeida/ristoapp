import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount } from '@vue/test-utils'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { defineComponent, h, ref } from 'vue'

import { ALL_ITEMS_PREVIEW, ROUTINE_PREVIEW } from '../test-support/fixtures'
import { stockCountService, type RoutinePreviewBody } from '../service'
import { routineFormDefaults, toPreviewBody } from './useRoutineForm'
import { useRoutinePreview } from './useRoutinePreview'

afterEach(() => {
  vi.useRealTimers()
  vi.restoreAllMocks()
})

describe('useRoutinePreview', () => {
  it('asks once, 400 ms after the last change', async () => {
    // Stock-Count 09 · case 05
    vi.useFakeTimers()
    const preview = vi.spyOn(stockCountService, 'previewRoutine').mockResolvedValue(ROUTINE_PREVIEW)
    const body = ref<RoutinePreviewBody | null>({ frequency: 'weekly', weekdays: [1], group_ids: [] })
    let api!: ReturnType<typeof useRoutinePreview>
    mount(
      defineComponent({
        setup() {
          api = useRoutinePreview(body)
          return () => h('div')
        },
      }),
      { global: { plugins: [[VueQueryPlugin, { queryClient: new QueryClient() }]] } },
    )
    await vi.advanceTimersByTimeAsync(500)
    preview.mockClear()

    body.value = { frequency: 'weekly', weekdays: [1, 2], group_ids: [] }
    await vi.advanceTimersByTimeAsync(100)
    body.value = { frequency: 'weekly', weekdays: [1, 2, 3], group_ids: [] }
    await vi.advanceTimersByTimeAsync(100)
    body.value = { frequency: 'weekly', weekdays: [1, 2, 3, 4], group_ids: [] }
    await vi.advanceTimersByTimeAsync(399)
    expect(preview).not.toHaveBeenCalled()

    await vi.advanceTimersByTimeAsync(1)
    await flushPromises()
    expect(preview).toHaveBeenCalledTimes(1)
    expect(preview).toHaveBeenCalledWith({ frequency: 'weekly', weekdays: [1, 2, 3, 4], group_ids: [] })
    expect(api.data.value).toEqual(ROUTINE_PREVIEW)
  })

  it('asks the total of all items with all_items and no group_ids', async () => {
    // Stock-Count 26 · case 04
    vi.useFakeTimers()
    const preview = vi.spyOn(stockCountService, 'previewRoutine').mockResolvedValue(ALL_ITEMS_PREVIEW)
    // A new routine: all items, no group chosen (D1)
    const body = ref(toPreviewBody({ ...routineFormDefaults(), weekdays: [2] }))
    let api!: ReturnType<typeof useRoutinePreview>
    mount(
      defineComponent({
        setup() {
          api = useRoutinePreview(body)
          return () => h('div')
        },
      }),
      { global: { plugins: [[VueQueryPlugin, { queryClient: new QueryClient() }]] } },
    )
    await vi.advanceTimersByTimeAsync(400)
    await flushPromises()
    expect(preview).toHaveBeenCalledWith({ frequency: 'weekly', weekdays: [2], all_items: true })
    expect(preview.mock.calls[0]![0]).not.toHaveProperty('group_ids')
    expect(api.data.value?.too_large).toBe(false)
  })
})
