import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { h } from 'vue'
import { createMemoryHistory, createRouter } from 'vue-router'

import { BaseTooltipProvider } from '@/shared/components'
import { isLabelReadingAvailable, requestLabelReading } from '@/shared/composables/useLabelReading'

import { LOT_ID, labelInfo, labelUse } from '../label-reading.fixtures'
import { inventoryService } from '../service'
import LabelReadingHost from './LabelReadingHost.vue'

afterEach(() => {
  document.body.innerHTML = ''
  vi.restoreAllMocks()
})

describe('LabelReadingHost (Inventory 32 · case 40)', () => {
  it('registers, opens with the request and answers changed when it closes', async () => {
    // The dialog reads the session from the auth store (Pinia): without it the render fails and the run hangs
    setActivePinia(createPinia())
    vi.spyOn(inventoryService, 'getLabel').mockResolvedValue(labelInfo())
    vi.spyOn(inventoryService, 'useLabel').mockResolvedValue(labelUse())
    const router = createRouter({ history: createMemoryHistory(), routes: [{ path: '/', component: { render: () => null } }] })
    const wrapper = mount(
      { render: () => h(BaseTooltipProvider, () => h(LabelReadingHost)) },
      { attachTo: document.body, global: { plugins: [router, [VueQueryPlugin, { queryClient: new QueryClient() }]] } },
    )
    expect(isLabelReadingAvailable()).toBe(true)

    const answer = requestLabelReading({ lotId: LOT_ID, portionNumber: 4 })
    await flushPromises()
    const dialog = document.querySelector<HTMLElement>('[role="dialog"]')!
    expect(dialog.textContent).toContain('Porção baixada.')
    ;[...dialog.querySelectorAll<HTMLButtonElement>('button')].find((node) => node.textContent?.startsWith('Concluir'))!.click()
    await flushPromises()

    await expect(answer).resolves.toEqual({ status: 'closed', changed: true })
    wrapper.unmount()
    expect(isLabelReadingAvailable()).toBe(false)
  })
})
