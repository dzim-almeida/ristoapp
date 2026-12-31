import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { ref, type Ref } from 'vue'

import BasePopover from './BasePopover.vue'

let mounted: VueWrapper | undefined

afterEach(() => {
  mounted?.unmount()
  mounted = undefined
  document.body.innerHTML = ''
})

function mountPopover(open: Ref<boolean> = ref(false), props = '') {
  mounted = mount(
    {
      components: { BasePopover },
      setup: () => ({ open }),
      template: `
        <BasePopover v-model:open="open" label="Período" ${props}>
          <template #trigger><button type="button" id="opener">Novembro</button></template>
          <p>Opções</p>
        </BasePopover>`,
    },
    { attachTo: document.body },
  )
  return open
}

const opener = () => document.querySelector<HTMLButtonElement>('#opener')!
const panel = () => document.querySelector<HTMLElement>('[role="dialog"]')

describe('BasePopover (UI 22)', () => {
  it('shows only the trigger while closed and the named panel after a click', async () => {
    // case 4
    const open = mountPopover()
    expect(panel()).toBeNull()

    opener().click()
    await flushPromises()

    expect(open.value).toBe(true)
    expect(panel()?.getAttribute('aria-label')).toBe('Período')
    expect(panel()?.textContent).toContain('Opções')
    expect(opener().getAttribute('aria-expanded')).toBe('true')
  })

  it('closes with Escape and gives the focus back to the trigger', async () => {
    // case 5
    const open = mountPopover()
    opener().focus()
    opener().click()
    await flushPromises()

    panel()!.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape', bubbles: true }))
    await flushPromises()

    expect(open.value).toBe(false)
    await vi.waitFor(() => expect(document.activeElement).toBe(opener()))
  })

  it('opens and closes from outside', async () => {
    // case 6
    const open = mountPopover(ref(true))
    await flushPromises()
    expect(panel()).not.toBeNull()

    open.value = false
    await flushPromises()
    expect(panel()).toBeNull()
  })

  it('keeps the panel inside the window, with the scroll in it', async () => {
    mountPopover(ref(true), 'width="w-80"')
    await flushPromises()

    expect(panel()!.classList).toContain('w-80')
    expect(panel()!.className).toContain('max-h-(--reka-popover-content-available-height)')
    expect(panel()!.classList).toContain('overflow-y-auto')
  })
})
