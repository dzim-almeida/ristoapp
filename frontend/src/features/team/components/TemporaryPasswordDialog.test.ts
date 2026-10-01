import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { h } from 'vue'

import { BaseTooltipProvider } from '@/shared/components'

import TemporaryPasswordDialog from './TemporaryPasswordDialog.vue'

const PASSWORD = 'K7QM-9XRT'

let wrapper: VueWrapper | undefined

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
  document.body.innerHTML = ''
  vi.restoreAllMocks()
})

async function mountDialog(props: Partial<{ open: boolean; variant: 'created' | 'reset' }> = {}) {
  const finish = vi.fn()
  wrapper = mount(
    {
      render: () =>
        h(BaseTooltipProvider, () =>
          h(TemporaryPasswordDialog, {
            open: true,
            variant: 'created',
            name: 'Fernanda Santos',
            email: 'fernanda.santos@exemplo.com',
            password: PASSWORD,
            onFinish: finish,
            ...props,
          }),
        ),
    },
    { attachTo: document.body },
  )
  await flushPromises()
  return { finish }
}

const dialog = () => document.querySelector<HTMLElement>('[role="dialog"]')
const button = (name: string) =>
  [...document.querySelectorAll<HTMLButtonElement>('[role="dialog"] button')].find((item) => item.textContent?.includes(name))

async function press(key: string): Promise<void> {
  ;(document.activeElement ?? document.body).dispatchEvent(new KeyboardEvent('keydown', { key, bubbles: true, cancelable: true }))
  await flushPromises()
}

describe('TemporaryPasswordDialog', () => {
  it('shows the title, the member and the password, with the focus on "Copiar Senha"', async () => {
    // case 23
    await mountDialog()

    expect(dialog()?.textContent).toContain('Senha Provisória Gerada')
    expect(dialog()?.textContent).toContain('Credencial emitida com sucesso para Fernanda Santos (fernanda.santos@exemplo.com).')
    expect(dialog()?.querySelector('[data-part="password"]')?.textContent).toBe(PASSWORD)
    expect(dialog()?.textContent).toContain('Válida por 7 dias.')
    expect(document.activeElement?.textContent).toContain('Copiar Senha')
  })

  it('stays open on Esc and on a click outside', async () => {
    // case 24
    await mountDialog()

    await press('Escape')
    await new Promise((resolve) => setTimeout(resolve, 0))
    document.body.dispatchEvent(new PointerEvent('pointerdown', { bubbles: true }))
    document.body.click()
    await flushPromises()

    expect(dialog()).not.toBeNull()
  })

  it('has no close button', async () => {
    // case 25
    await mountDialog()

    const buttons = [...dialog()!.querySelectorAll('button')].map((item) => item.getAttribute('aria-label') ?? item.textContent?.trim())
    expect(buttons).toEqual(['Copiar Senha', 'Concluir e Fechar'])
  })

  it('copies the password', async () => {
    // case 26
    const writeText = vi.fn().mockResolvedValue(undefined)
    vi.stubGlobal('navigator', { ...navigator, clipboard: { writeText } })
    await mountDialog()

    button('Copiar Senha')!.click()
    await flushPromises()

    expect(writeText).toHaveBeenCalledWith(PASSWORD)
    expect(button('Copiado!')).toBeDefined()
    vi.unstubAllGlobals()
  })

  it('keeps the password visible when the clipboard fails', async () => {
    // case 27
    vi.stubGlobal('navigator', { ...navigator, clipboard: { writeText: vi.fn().mockRejectedValue(new Error('denied')) } })
    await mountDialog()

    button('Copiar Senha')!.click()
    await flushPromises()

    expect(button('Não foi possível copiar')).toBeDefined()
    expect(dialog()?.querySelector('[data-part="password"]')?.textContent).toBe(PASSWORD)
    vi.unstubAllGlobals()
  })

  it('tells that the old password stopped working on a reset', async () => {
    // case 28
    await mountDialog({ variant: 'reset' })

    expect(dialog()?.textContent).toContain(
      'Nova credencial emitida para Fernanda Santos (fernanda.santos@exemplo.com). A senha anterior deixou de funcionar.',
    )
  })

  it('reads the password character by character to screen readers', async () => {
    // case 29
    await mountDialog()

    const visual = dialog()!.querySelector('[data-part="password"]')!
    expect(visual.getAttribute('aria-hidden')).toBe('true')
    expect(dialog()!.querySelector('.sr-only[data-part="password-spoken"]')?.textContent).toBe('K 7 Q M - 9 X R T')
  })

  it('emits finish on "Concluir e Fechar" and unmounts the panel when closed', async () => {
    // case 30
    const { finish } = await mountDialog()

    button('Concluir e Fechar')!.click()
    expect(finish).toHaveBeenCalledTimes(1)

    // Closed (the view drops the password with it): nothing of the panel stays in the DOM
    wrapper!.unmount()
    wrapper = undefined
    await mountDialog({ open: false })
    expect(document.body.textContent).not.toContain(PASSWORD)
  })
})
