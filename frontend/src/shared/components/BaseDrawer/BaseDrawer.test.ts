import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { ref } from 'vue'

import BaseTooltipProvider from '../BaseTooltip/BaseTooltipProvider.vue'
import BaseDrawer from './BaseDrawer.vue'

let mounted: VueWrapper | undefined

afterEach(() => {
  mounted?.unmount()
  mounted = undefined
  document.body.innerHTML = ''
})

function mountDrawer(open = ref(true)) {
  mounted = mount(
    {
      components: { BaseDrawer, BaseTooltipProvider },
      setup: () => ({ open }),
      template: `
        <BaseTooltipProvider>
          <BaseDrawer v-model:open="open" title="Menu">
            <a href="#painel">Painel</a>
          </BaseDrawer>
        </BaseTooltipProvider>`,
    },
    { attachTo: document.body },
  )
  return open
}

const dialog = () => document.querySelector<HTMLElement>('[role="dialog"]')

describe('BaseDrawer', () => {
  it('is a dialog named by its title, with the focus inside', async () => {
    // UI-03 case 09
    mountDrawer()
    await flushPromises()

    const panel = dialog()!
    expect(panel).not.toBeNull()
    const title = document.getElementById(panel.getAttribute('aria-labelledby')!)
    expect(title?.textContent).toBe('Menu')
    await vi.waitFor(() => expect(panel.contains(document.activeElement)).toBe(true))
  })

  it('closes with Escape', async () => {
    // UI-03 case 10
    const open = mountDrawer()
    await flushPromises()

    dialog()!.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape', bubbles: true }))
    await flushPromises()

    expect(open.value).toBe(false)
  })

  it('closes with the close button', async () => {
    const open = mountDrawer()
    await flushPromises()

    document.querySelector<HTMLButtonElement>('button[aria-label="Fechar"]')!.click()
    await flushPromises()

    expect(open.value).toBe(false)
  })
})
