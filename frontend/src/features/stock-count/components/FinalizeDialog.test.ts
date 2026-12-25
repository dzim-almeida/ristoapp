import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { afterEach, describe, expect, it } from 'vitest'
import { h } from 'vue'

import { BaseTooltipProvider } from '@/shared/components'

import { NOW } from '../test-support/fixtures'
import FinalizeDialog from './FinalizeDialog.vue'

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
          h(FinalizeDialog, {
            open: true,
            code: 'CT-0041',
            subtitle: 'Contagem da semana · 3 cartões · 148 insumos',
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

describe('FinalizeDialog', () => {
  it('says the cut: now on the first finalization, the one written on a new one', async () => {
    // Stock-Count 19 · case 11, Stock-Count 56 · case 25
    await open(null)
    expect(text()).toContain('Finalizar a contagem CT-0041?')
    expect(document.querySelector('[data-part="submit-cards"]')!.textContent?.replace(/\s+/g, ' ').trim()).toBe('Insumos148Etiquetas lidas62Potes pesados5')
    expect(text()).toContain('A finalização é o corte do ciclo')
    expect(text()).toContain('Cada cartão é levado ao corte pelo livro: as compras, produções e outros lançamentos com data entre o envio do cartão e agora entram na conta.')
    expect(text()).toContain('Finalizar de novo, depois de uma recontagem, não muda o corte.')
    // F11 (2026-12-04): the cut is the moment of the finalization, not the one the dialog opened
    expect(document.querySelector('[data-part="cut"]')!.textContent).toBe('Corte: ao finalizar, hoje (24/11/2026)')
    ;[...document.querySelectorAll<HTMLButtonElement>('[role="dialog"] button')].find((node) => node.textContent?.trim() === 'Finalizar contagem')!.click()
    expect(confirmed).toBe(1)
    wrapper!.unmount()

    await open('2026-11-23T17:10:00Z')
    expect(document.querySelector('[data-part="cut"]')!.textContent).toBe('Corte: 23/11/2026 às 14:10')
  })
})
