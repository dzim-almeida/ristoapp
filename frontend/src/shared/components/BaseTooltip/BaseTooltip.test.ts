import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { afterEach, describe, expect, it } from 'vitest'

import BaseTooltip from './BaseTooltip.vue'
import BaseTooltipProvider from './BaseTooltipProvider.vue'

let mounted: VueWrapper | undefined

afterEach(() => {
  mounted?.unmount()
  mounted = undefined
  document.body.innerHTML = ''
})

function mountTooltip(props: Record<string, unknown> = {}) {
  mounted = mount(
    {
      components: { BaseTooltip, BaseTooltipProvider },
      setup: () => ({ props }),
      template: `
        <BaseTooltipProvider>
          <BaseTooltip text="Recolher menu" v-bind="props">
            <button type="button" aria-label="Recolher menu">«</button>
          </BaseTooltip>
        </BaseTooltipProvider>`,
    },
    { attachTo: document.body },
  )
  return mounted
}

const button = () => document.querySelector('button')!
const tooltip = () => document.querySelector('[role="tooltip"]')

async function focusTrigger(): Promise<void> {
  button().focus()
  await flushPromises()
}

describe('BaseTooltip', () => {
  it('shows the text when the trigger gets the focus and hides it with Escape', async () => {
    // UI-03 case 07
    mountTooltip()

    await focusTrigger()
    expect(tooltip()?.textContent).toBe('Recolher menu')

    document.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape', bubbles: true }))
    await flushPromises()
    expect(tooltip()).toBeNull()
  })

  it('never shows when disabled', async () => {
    // UI-03 case 08
    mountTooltip({ disabled: true })

    await focusTrigger()
    button().dispatchEvent(new PointerEvent('pointermove', { bubbles: true, pointerType: 'mouse' }))
    await new Promise((resolve) => setTimeout(resolve, 350))
    await flushPromises()

    expect(tooltip()).toBeNull()
  })

  it('describes the trigger with the text by default', async () => {
    mountTooltip()

    await focusTrigger()

    const describedBy = button().getAttribute('aria-describedby')
    expect(describedBy).toBeTruthy()
    expect(document.getElementById(describedBy!)?.textContent).toContain('Recolher menu')
  })

  it('does not describe the trigger when decorative, so the name is not read twice', async () => {
    // UI-03 §10.2 and §10.4
    mountTooltip({ decorative: true })

    await focusTrigger()

    expect(tooltip()?.textContent).toBe('Recolher menu')
    expect(button().hasAttribute('aria-describedby')).toBe(false)
  })
})
