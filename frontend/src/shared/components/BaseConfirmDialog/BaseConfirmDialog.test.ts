import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { ref } from 'vue'

import BaseConfirmDialog from './BaseConfirmDialog.vue'

let mounted: VueWrapper | undefined

afterEach(() => {
  mounted?.unmount()
  mounted = undefined
  document.body.innerHTML = ''
})

async function mountConfirm(props = '') {
  const open = ref(false)
  const confirmed = vi.fn()
  mounted = mount(
    {
      components: { BaseConfirmDialog },
      setup: () => ({ open, confirmed }),
      template: `
        <BaseConfirmDialog
          v-model:open="open"
          title="Desativar o acesso de Marcos Silva?"
          confirm-label="Desativar"
          ${props}
          @confirm="confirmed"
        >
          Ele sai do sistema em até 15 minutos.
        </BaseConfirmDialog>`,
    },
    { attachTo: document.body },
  )
  open.value = true
  await flushPromises()
  return { open, confirmed }
}

const button = (name: string) =>
  [...document.querySelectorAll<HTMLButtonElement>('button')].find((b) => b.textContent?.trim() === name)!

async function press(key: string): Promise<void> {
  ;(document.activeElement ?? document.body).dispatchEvent(
    new KeyboardEvent('keydown', { key, bubbles: true, cancelable: true }),
  )
  await flushPromises()
}

describe('BaseConfirmDialog', () => {
  it('is an alertdialog focused on Cancelar', async () => {
    // case 05
    await mountConfirm()

    expect(document.querySelector('[role="alertdialog"]')).not.toBeNull()
    await vi.waitFor(() => expect(document.activeElement).toBe(button('Cancelar')))
  })

  it('emits confirm and stays open', async () => {
    // case 06
    const { open, confirmed } = await mountConfirm()

    button('Desativar').click()
    await flushPromises()

    expect(confirmed).toHaveBeenCalledTimes(1)
    expect(open.value).toBe(true)
  })

  it('while loading, Escape does not close and both buttons are blocked', async () => {
    // case 07
    const { open, confirmed } = await mountConfirm(':loading="true"')

    await press('Escape')
    button('Cancelar').click()
    document.querySelector<HTMLButtonElement>('[data-part="confirm"]')!.click()
    await flushPromises()

    expect(open.value).toBe(true)
    expect(confirmed).not.toHaveBeenCalled()
    expect(button('Cancelar').disabled).toBe(true)
  })

  it('does not close on a click outside', async () => {
    // case 08
    const { open } = await mountConfirm()
    await new Promise((resolve) => setTimeout(resolve, 0))

    document.body.dispatchEvent(new PointerEvent('pointerdown', { bubbles: true }))
    document.body.click()
    await flushPromises()

    expect(open.value).toBe(true)
  })

  it('Cancelar closes it', async () => {
    const { open } = await mountConfirm()

    button('Cancelar').click()
    await flushPromises()

    expect(open.value).toBe(false)
  })
})
