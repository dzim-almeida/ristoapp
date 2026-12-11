import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { afterEach, describe, expect, it } from 'vitest'
import { h } from 'vue'

import { BaseTooltipProvider } from '@/shared/components'

import { NOW } from '../test-support/fixtures'
import SubmitDialog from './SubmitDialog.vue'

let wrapper: VueWrapper | undefined
let confirmed = 0

afterEach(() => {
  wrapper?.unmount()
  document.body.innerHTML = ''
  confirmed = 0
})

async function open(cutAt: string | null) {
  wrapper = mount(
    {
      render: () =>
        h(BaseTooltipProvider, () =>
          h(SubmitDialog, {
            open: true,
            code: 'CT-0041',
            subtitle: 'Contagem da semana · 148 insumos',
            items: 148,
            labels: { labels: 62, pots: 5 },
            cutAt,
            now: NOW,
            onConfirm: () => (confirmed += 1),
          }),
        ),
    },
    { attachTo: document.body },
  )
  await flushPromises()
}
const text = () => document.querySelector('[role="dialog"]')!.textContent ?? ''

describe('SubmitDialog', () => {
  it('says the cut: now on the first submission, the one written on a new one', async () => {
    // Stock-Count 19 · case 11
    await open(null)
    expect(text()).toContain('Enviar a contagem CT-0041?')
    expect(document.querySelector('[data-part="submit-cards"]')!.textContent?.replace(/\s+/g, ' ').trim()).toBe('Insumos148Etiquetas lidas62Potes pesados5')
    expect(text()).toContain('O primeiro envio é o corte do ciclo')
    // F11 (2026-12-04): the cut is the moment of the submission, not the one the dialog opened
    expect(document.querySelector('[data-part="cut"]')!.textContent).toBe('Corte: ao enviar, hoje (24/11/2026)')
    ;[...document.querySelectorAll<HTMLButtonElement>('[role="dialog"] button')].find((node) => node.textContent?.trim() === 'Enviar contagem')!.click()
    expect(confirmed).toBe(1)
    wrapper!.unmount()

    await open('2026-11-23T17:10:00Z')
    expect(document.querySelector('[data-part="cut"]')!.textContent).toBe('Corte: 23/11/2026 às 14:10')
  })
})
