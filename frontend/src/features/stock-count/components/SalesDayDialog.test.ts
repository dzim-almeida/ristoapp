import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { afterEach, describe, expect, it } from 'vitest'
import { h } from 'vue'

import { BaseSelect, BaseTooltipProvider } from '@/shared/components'

import type { SalesDay } from '../schemas/execution-detail.schema'
import { SALES_DAY } from '../test-support/fixtures'
import SalesDayDialog from './SalesDayDialog.vue'

let wrapper: VueWrapper | undefined
let sent: string[] = []

afterEach(() => {
  wrapper?.unmount()
  document.body.innerHTML = ''
  sent = []
})

async function open(salesDay: SalesDay = SALES_DAY, errors: { error?: string; dayError?: string } = {}) {
  wrapper = mount(
    { render: () => h(BaseTooltipProvider, () => h(SalesDayDialog, { open: true, salesDay, ...errors, onConfirm: (day: string) => sent.push(day) })) },
    { attachTo: document.body },
  )
  await flushPromises()
}
const dialog = () => document.querySelector('[role="dialog"]')!
const button = (label: string) => [...dialog().querySelectorAll<HTMLButtonElement>('button')].find((node) => node.textContent?.trim() === label)!

describe('SalesDayDialog (Stock-Count 61 · case 11)', () => {
  it('confirms the suggested day, with no "Confirmar depois"', async () => {
    await open()
    expect(dialog().textContent).toContain('Confirmar o dia de vendas')
    expect(dialog().textContent).toContain('O CMV em R$ não muda. Muda só o faturamento comparado com ele.')
    expect(wrapper!.getComponent(BaseSelect).props('options').map((option: { value: string | null }) => option.value)).toEqual(['2026-11-24', '2026-11-23', '2026-11-22'])
    button('Salvar').click()
    expect(sent).toEqual(['2026-11-23'])
  })

  it('corrects the confirmed day and keeps "Salvar" off without one', async () => {
    await open({ ...SALES_DAY, confirmed: '2026-11-24' })
    expect(dialog().textContent).toContain('Corrigir o dia de vendas')
    button('Salvar').click()
    expect(sent).toEqual(['2026-11-24'])
    wrapper!.unmount()
    document.body.innerHTML = ''
    await open({ ...SALES_DAY, suggested: null })
    expect(button('Salvar').disabled).toBe(true)
  })

  it('shows the refusal of the day in the field and another failure above it', async () => {
    await open(SALES_DAY, { dayError: 'O último dia de vendas deve ficar entre 22/11/2026 e 24/11/2026.' })
    expect(dialog().querySelector('[data-part="error"]')!.textContent).toContain('O último dia de vendas deve ficar entre')
    wrapper!.unmount()
    document.body.innerHTML = ''
    await open(SALES_DAY, { error: 'A contagem mudou de situação. Atualize a página.' })
    expect(dialog().querySelector('[role="alert"]')!.textContent).toContain('A contagem mudou de situação.')
  })
})
