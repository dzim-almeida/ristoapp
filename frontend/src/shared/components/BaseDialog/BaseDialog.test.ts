import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { ref } from 'vue'

import BaseTooltipProvider from '../BaseTooltip/BaseTooltipProvider.vue'
import BaseDialog from './BaseDialog.vue'

let mounted: VueWrapper | undefined

afterEach(() => {
  mounted?.unmount()
  mounted = undefined
  document.body.innerHTML = ''
})

/** Opener focused, then the dialog opens: the focus must come back to it on close. */
async function mountDialog(props = '', open = ref(false)) {
  const closed = vi.fn()
  mounted = mount(
    {
      components: { BaseDialog, BaseTooltipProvider },
      setup: () => ({ open, closed }),
      template: `
        <BaseTooltipProvider>
          <button id="opener" type="button" @click="open = true">Abrir</button>
          <BaseDialog v-model:open="open" title="Senha Provisória Gerada" ${props} @close="closed">
            <p>Credencial emitida.</p>
            <button id="copy" type="button">Copiar Senha</button>
            <template #footer><button id="finish" type="button" @click="open = false">Concluir</button></template>
          </BaseDialog>
        </BaseTooltipProvider>`,
    },
    { attachTo: document.body },
  )
  const opener = document.getElementById('opener') as HTMLButtonElement
  opener.focus()
  open.value = true
  await flushPromises()
  return { open, closed, opener }
}

const dialog = () => document.querySelector<HTMLElement>('[role="dialog"]')

async function press(key: string): Promise<void> {
  ;(document.activeElement ?? document.body).dispatchEvent(
    new KeyboardEvent('keydown', { key, bubbles: true, cancelable: true }),
  )
  await flushPromises()
}

async function clickOutside(): Promise<void> {
  // reka-ui listens to pointerdown outside the content, armed one tick after opening
  await new Promise((resolve) => setTimeout(resolve, 0))
  document.body.dispatchEvent(new PointerEvent('pointerdown', { bubbles: true }))
  document.body.dispatchEvent(new PointerEvent('pointerup', { bubbles: true }))
  document.body.click()
  await flushPromises()
}

describe('BaseDialog', () => {
  it('is a dialog named by its title, focused on the first element of the body', async () => {
    // case 01
    await mountDialog()

    const panel = dialog()!
    const title = document.getElementById(panel.getAttribute('aria-labelledby')!)
    expect(title?.textContent?.trim()).toBe('Senha Provisória Gerada')
    await vi.waitFor(() => expect(document.activeElement?.id).toBe('copy'))
  })

  it.each([
    ['Escape', () => press('Escape')],
    ['click outside', clickOutside],
    ['close button', async () => {
      document.querySelector<HTMLButtonElement>('button[aria-label="Fechar"]')!.click()
      await flushPromises()
    }],
  ])('closes with %s, emits close and gives the focus back', async (_, action) => {
    // case 02
    const { open, closed, opener } = await mountDialog()

    await action()

    expect(open.value).toBe(false)
    expect(closed).toHaveBeenCalledTimes(1)
    await vi.waitFor(() => expect(document.activeElement).toBe(opener))
  })

  it('without dismissible, stays open on Escape and click outside, and has no close button', async () => {
    // case 03
    const { open } = await mountDialog(':dismissible="false"')

    await press('Escape')
    await clickOutside()

    expect(open.value).toBe(true)
    expect(document.querySelector('button[aria-label="Fechar"]')).toBeNull()
  })

  it('links the description with aria-describedby', async () => {
    // case 04
    await mountDialog('description="Mostrada uma única vez."')

    const described = document.getElementById(dialog()!.getAttribute('aria-describedby')!)
    expect(described?.textContent).toBe('Mostrada uma única vez.')
  })

  it('renders the footer on the muted strip', async () => {
    await mountDialog()

    const footer = document.getElementById('finish')!.parentElement!
    expect(footer.classList.contains('bg-surface-muted')).toBe(true)
  })
})
