import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { afterEach, describe, expect, it } from 'vitest'
import { h } from 'vue'

import { BaseSelect, BaseTooltipProvider } from '@/shared/components'

import type { SalesDay } from '../schemas/execution-detail.schema'
import { NOW, SALES_DAY } from '../test-support/fixtures'
import FinalizeDialog from './FinalizeDialog.vue'

let wrapper: VueWrapper | undefined
let confirmed = 0
let sent: unknown[] = []

afterEach(() => {
  wrapper?.unmount()
  document.body.innerHTML = ''
  confirmed = 0
  sent = []
})

async function open(cutAt: string | null, salesDay: SalesDay | null = null) {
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
            salesDay,
            onConfirm: (...values: unknown[]) => {
              confirmed += 1
              sent = values
            },
          }),
        ),
    },
    { attachTo: document.body },
  )
  await flushPromises()
}
const text = () => document.querySelector('[role="dialog"]')!.textContent ?? ''
const finalize = () => [...document.querySelectorAll<HTMLButtonElement>('[role="dialog"] button')].find((node) => node.textContent?.trim() === 'Finalizar contagem')!.click()
const chosen = () => wrapper!.getComponent(BaseSelect).props()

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

  it('has no field without the day of sales, and sends nothing', async () => {
    // Stock-Count 61 · case 08
    await open(null)
    expect(document.querySelector('[data-part="sales-day"]')).toBeNull()
    finalize()
    expect(sent).toEqual([])
  })

  it('comes with the suggested day, offers "Confirmar depois" and sends null with its warning', async () => {
    // Stock-Count 61 · case 08
    await open(null, SALES_DAY)
    expect(text()).toContain('Último dia de vendas incluído')
    expect(chosen().modelValue).toBe('2026-11-23')
    expect(chosen().options.map((option: { label: string }) => option.label)).toEqual([
      'Ter 24/11/2026', 'Seg 23/11/2026 (sugerido)', 'Dom 22/11/2026', 'Confirmar depois',
    ])
    expect(document.querySelector('[data-part="later-note"]')).toBeNull()
    finalize()
    expect(sent).toEqual(['2026-11-23'])

    wrapper!.getComponent(BaseSelect).vm.$emit('update:modelValue', null)
    await flushPromises()
    expect(document.querySelector('[data-part="later-note"]')!.textContent?.trim()).toBe(
      'Sem esse dia, o CMV % deste ciclo não aparece. Você pode confirmar no resultado da contagem.',
    )
    finalize()
    expect(sent).toEqual([null])
  })

  it('prefers the confirmed day, and then has no "Confirmar depois"', async () => {
    // Stock-Count 61 · case 08
    await open('2026-11-23T17:10:00Z', { ...SALES_DAY, confirmed: '2026-11-22' })
    expect(chosen().modelValue).toBe('2026-11-22')
    expect(chosen().options.map((option: { value: string | null }) => option.value)).toEqual(['2026-11-24', '2026-11-23', '2026-11-22'])
  })

  it('warns when the measurements crossed more than one day', async () => {
    // Stock-Count 61 · case 09
    await open(null, SALES_DAY)
    expect(document.querySelector('[data-part="spans-days"]')).toBeNull()
    wrapper!.unmount()
    document.body.innerHTML = ''
    await open(null, { ...SALES_DAY, spans_days: true })
    expect(document.querySelector('[data-part="spans-days"]')!.textContent).toContain(
      'As medições atravessaram mais de um dia. Confira qual foi o último dia de vendas antes da contagem.',
    )
  })
})
