import { flushPromises } from '@vue/test-utils'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { ref } from 'vue'

import { dashboardService } from '../service'
import { MEAT_ITEMS, NOVEMBER_CMV, OPEN_CMV } from '../test-support/fixtures'
import { withSetup } from '../test-support/test-utils'
import type { PeriodChoice } from '../types'
import { useCmv } from './useCmv'
import { useGroupItems } from './useGroupItems'

const NOVEMBER: PeriodChoice = { period: 'month', month: '2026-11' }

afterEach(() => vi.restoreAllMocks())

describe('the queries of the Painel', () => {
  it('never shows the numbers of the period before under the new one', async () => {
    // Dashboard 07 · case 09
    const period = ref<PeriodChoice | null>(NOVEMBER)
    const getCmv = vi.spyOn(dashboardService, 'getCmv').mockResolvedValueOnce(NOVEMBER_CMV).mockResolvedValue(OPEN_CMV)
    const { api } = await withSetup(() => useCmv(period))
    await flushPromises()
    expect(api.data.value).toEqual(NOVEMBER_CMV)

    period.value = { period: 'open' }
    await Promise.resolve()

    expect([api.isPending.value, api.data.value]).toEqual([true, undefined])
    await flushPromises()
    expect(api.data.value).toEqual(OPEN_CMV)
    expect(getCmv).toHaveBeenLastCalledWith({ period: 'open' })
  })

  it('shows what is kept and asks again when the screen comes back', async () => {
    // case 09
    const getCmv = vi.spyOn(dashboardService, 'getCmv').mockResolvedValue(NOVEMBER_CMV)
    const first = await withSetup(() => useCmv(ref(NOVEMBER)))
    await flushPromises()
    first.wrapper.unmount()

    const second = await withSetup(() => useCmv(ref(NOVEMBER)), { client: first.client })

    expect(second.api.data.value).toEqual(NOVEMBER_CMV)
    expect(getCmv).toHaveBeenCalledTimes(2)
  })

  it('asks five items, only of an open group', async () => {
    const groupId = ref<string | null>(null)
    const getItems = vi.spyOn(dashboardService, 'getItems').mockResolvedValue(MEAT_ITEMS)
    const { api } = await withSetup(() => useGroupItems(ref(NOVEMBER), groupId))
    await flushPromises()
    expect(getItems).not.toHaveBeenCalled()

    groupId.value = 'group-1'
    await flushPromises()

    expect(getItems).toHaveBeenCalledWith(NOVEMBER, { groupId: 'group-1', page: 1, pageSize: 5 })
    expect(api.data.value).toEqual(MEAT_ITEMS)
  })
})
