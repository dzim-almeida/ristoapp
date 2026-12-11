import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount } from '@vue/test-utils'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { h } from 'vue'

import { operatorsService } from '@/shared/api/operators'
import { BaseTooltipProvider } from '@/shared/components'
import { isLabelReadingAvailable, requestLabelReading } from '@/shared/composables/useLabelReading'

import { ORDER_ID } from '../label-reading.fixtures'
import DeviceLabelReadingHost from './DeviceLabelReadingHost.vue'

vi.mock('@/shared/composables/useDeviceSound', () => ({ useDeviceSound: () => ({ play: vi.fn() }) }))

afterEach(() => {
  document.body.innerHTML = ''
  vi.restoreAllMocks()
})

describe('DeviceLabelReadingHost (Operational 10 §11.1)', () => {
  it('registers the bridge while mounted and opens on the order of the request', async () => {
    // case 19
    vi.spyOn(operatorsService, 'listOperators').mockResolvedValue([])
    expect(isLabelReadingAvailable()).toBe(false)
    const wrapper = mount(
      { render: () => h(BaseTooltipProvider, () => h(DeviceLabelReadingHost)) },
      { attachTo: document.body, global: { plugins: [[VueQueryPlugin, { queryClient: new QueryClient() }]] } },
    )
    expect(isLabelReadingAvailable()).toBe(true)

    const answer = requestLabelReading({ order: { id: ORDER_ID, code: 'OP-2026-090' } })
    await flushPromises()
    const dialog = document.querySelector<HTMLElement>('[role="dialog"]')!
    expect(dialog.textContent).toContain('As leituras entram na OP-2026-090.')
    expect(dialog.textContent).toContain('Lidas agora · 0')

    ;[...dialog.querySelectorAll<HTMLButtonElement>('button')].find((node) => node.textContent?.trim() === 'Cancelar')!.click()
    await flushPromises()
    await expect(answer).resolves.toEqual({ status: 'closed', changed: false })

    wrapper.unmount()
    expect(isLabelReadingAvailable()).toBe(false)
  })
})
