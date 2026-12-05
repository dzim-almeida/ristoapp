import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { afterEach, describe, expect, it } from 'vitest'
import { h } from 'vue'

import { BaseTooltipProvider } from '@/shared/components'

import { executionInProgress, PENDINGS, RESULT_SUMMARY } from '../fixtures'
import ValidateDialog from './ValidateDialog.vue'

let wrapper: VueWrapper | undefined
let events: unknown[][] = []

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
  events = []
  document.body.innerHTML = ''
})

async function open(props: Record<string, unknown> = {}) {
  wrapper = mount(
    {
      render: () =>
        h(BaseTooltipProvider, () =>
          h(ValidateDialog, {
            open: true,
            execution: executionInProgress({ status: 'awaiting_validation', closing_day: '2026-11-24', covers_all_items: true, period_start: '2026-11-17' }),
            summary: RESULT_SUMMARY,
            cutAt: PENDINGS.cut_at,
            onConfirm: (attested: boolean, day: string | null) => events.push(['confirm', attested, day]),
            onPendings: () => events.push(['pendings']),
            ...props,
          }),
        ),
    },
    { attachTo: document.body },
  )
  await flushPromises()
}
const dialog = () => document.querySelector<HTMLElement>('[role="dialog"]')!
const button = (text: string) => [...dialog().querySelectorAll<HTMLButtonElement>('button')].find((node) => node.textContent?.trim() === text)!

describe('ValidateDialog', () => {
  it('shows the cards and validates only with the purchases box', async () => {
    // Stock-Count 19 · case 16
    await open()
    expect(dialog().textContent).toContain('Validar e baixar o estoque?')
    expect(dialog().querySelector('[data-part="validate-summary"]')!.textContent?.replace(/\s+/g, ' ')).toBe('Sai−R$ 214,40Sobras+R$ 38,00Insumos14CorteTer 24/11 · 11:10')
    // F11 (2026-12-04): the cut breaks into day and time, so the narrow card does not cut it
    expect(dialog().querySelector('[data-part="validate-cut"] [data-part="validate-cut-time"]')!.textContent).toBe('· 11:10')
    expect(dialog().querySelector('[data-part="validate-cut"] dd')!.className).not.toContain('whitespace-nowrap')
    expect(dialog().querySelector('[data-part="window"]')!.textContent?.trim()).toBe('Janela: até Ter 24/11 · 11:10. Fica na trilha com seu nome e a hora.')
    expect(button('Validar e baixar').disabled).toBe(true)

    const box = dialog().querySelector<HTMLInputElement>('input[type="checkbox"]')!
    box.click()
    await flushPromises()
    expect(button('Validar e baixar').disabled).toBe(false)
    button('Validar e baixar').click()
    expect(events).toEqual([['confirm', true, '2026-11-24']])
  })

  it('shows the error of the purchases and the names the API refused', async () => {
    // Stock-Count 19 · case 16 and §7
    await open({ purchasesError: 'Confirme que as compras da janela estão lançadas.', error: 'Há sobra em insumo sem custo médio. Lance a Entrada antes de validar.', refusedNames: ['Molho de Pimenta Artesanal'] })
    expect(dialog().textContent).toContain('Confirme que as compras da janela estão lançadas.')
    expect(dialog().querySelector('[data-part="validate-error"]')!.textContent).toContain('Há sobra em insumo sem custo médio. Lance a Entrada antes de validar.')
    expect(dialog().querySelector('[data-part="refused-names"]')!.textContent).toBe('Molho de Pimenta Artesanal')
  })

  it('turns into F06 with the new pendings, and "Ver pendências" asks the drawer', async () => {
    // Stock-Count 19 · case 16
    await open({ newPendings: [{ kind: 'recount', name: 'Cerveja Long Neck 355 ml' }] })
    expect(dialog().textContent).toContain('Apareceu uma pendência')
    expect(dialog().querySelector('[data-part="new-pending"]')!.textContent).toContain('Cerveja Long Neck 355 ml: meça de novo')
    expect(button('Validar e baixar')).toBeUndefined()
    button('Ver pendências').click()
    expect(events).toEqual([['pendings']])
  })

  it('marks the declared day; changing it and confirming sends the new one; F06 has no period', async () => {
    // Stock-Count 32 · case 6
    await open()
    const block = () => dialog().querySelector('[data-part="closing-period"]')
    const radios = () => [...dialog().querySelectorAll<HTMLElement>('[data-part="closing-period"] [role="radio"]')]
    expect(block()!.textContent).toContain('Período desta contagem')
    expect(dialog().querySelector('[data-part="period-start"]')!.textContent?.trim()).toBe('De 17/11')
    expect(radios().map((radio) => radio.textContent?.replace(/\s+/g, ' ').trim())).toEqual(['Seg, 23/11Dia anterior', 'Ter, 24/11Dia do corte'])
    expect(radios()[1]!.getAttribute('aria-checked')).toBe('true')
    expect(block()!.textContent).toContain('As vendas até o dia marcado entram nesta contagem. Depois de validada, o dia não muda.')

    radios()[0]!.click()
    await flushPromises()
    dialog().querySelector<HTMLInputElement>('input[type="checkbox"]')!.click()
    await flushPromises()
    button('Validar e baixar').click()
    expect(events).toEqual([['confirm', true, '2026-11-23']])
    wrapper!.unmount()

    await open({ newPendings: [{ kind: 'recount', name: 'Batata Inglesa' }] })
    expect(dialog().querySelector('[data-part="closing-period"]')).toBeNull()
  })

  it('drops a marked day that is not among the new choices', async () => {
    // Stock-Count 32 §6.1: after a COUNT_CLOSING_DAY_INVALID the execution is read again
    await open()
    await wrapper!.setProps({})
    wrapper!.unmount()
    await open({ execution: executionInProgress({ status: 'awaiting_validation', closing_day: '2026-11-22', closing_day_choices: { previous: '2026-11-23', same: '2026-11-24' } }) })
    const radios = [...dialog().querySelectorAll<HTMLElement>('[data-part="closing-period"] [role="radio"]')]
    expect(radios.every((radio) => radio.getAttribute('aria-checked') === 'false')).toBe(true)
    dialog().querySelector<HTMLInputElement>('input[type="checkbox"]')!.click()
    await flushPromises()
    expect(button('Validar e baixar').disabled).toBe(true)
  })
})
