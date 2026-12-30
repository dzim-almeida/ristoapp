import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { h } from 'vue'

import { BaseTooltipProvider } from '@/shared/components'

import { ADJUSTED_CYCLE_DETAIL, CYCLE_DETAIL } from '../test-support/fixtures'
import type { CycleDetail } from '../schemas/cmv.schema'
import { mockScreenWidth } from '../test-support/test-screen'
import CycleItemsTable from './CycleItemsTable.vue'

let wrapper: VueWrapper | undefined

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
  document.body.innerHTML = ''
  vi.unstubAllGlobals()
})

async function mountTable(cycle: CycleDetail = CYCLE_DETAIL) {
  wrapper = mount({ render: () => h(BaseTooltipProvider, () => h(CycleItemsTable, { cycle })) }, { attachTo: document.body })
  await flushPromises()
}

describe('CycleItemsTable', () => {
  it('Stock-Count 43 case 5: the column "Ajuste de custo" only with an adjustment', async () => {
    mockScreenWidth(1280)
    await mountTable(ADJUSTED_CYCLE_DETAIL)
    const headers = wrapper!.findAll('thead th').map((node) => node.text())
    expect(headers).toEqual(['Insumo', 'Saldo inicial', 'Entradas', 'Ajuste de custo', 'Saldo final', 'CMV'])
    expect(wrapper!.findAll('[data-part="item-adjustment"]').map((node) => node.text())).toEqual(['R$ 500,00', 'R$ 10,00'])
    expect(wrapper!.get('[data-part="total-adjustment"]').text()).toBe('R$ 510,00')
    wrapper!.unmount()

    await mountTable()
    expect(wrapper!.findAll('thead th').map((node) => node.text())).not.toContain('Ajuste de custo')
    wrapper!.unmount()

    mockScreenWidth(390)
    await mountTable(ADJUSTED_CYCLE_DETAIL)
    expect(wrapper!.findAll('[data-part="card"]')[0]!.get('[data-part="item-adjustment"]').text()).toBe('R$ 500,00')
  })


  it('is a table on the desktop, the items and the totals row', async () => {
    // Responsive review 2026-12-14
    mockScreenWidth(1280)
    await mountTable()

    expect(wrapper!.findAll('tbody tr')).toHaveLength(CYCLE_DETAIL.items.length + 1)
    expect(wrapper!.find('[data-part="card"]').exists()).toBe(false)
  })

  it('turns each item into a card on a phone, with the CMV at the top and the three balances under it', async () => {
    // Responsive review 2026-12-14: the CMV column was off the screen, behind a sideways scroll
    mockScreenWidth(390)
    await mountTable()

    const cards = wrapper!.findAll('[data-part="card"]')
    expect(wrapper!.find('table').exists()).toBe(false)
    expect(cards).toHaveLength(CYCLE_DETAIL.items.length + 1)
    const first = cards[0]!
    expect(first.get('[data-part="item-name"]').text()).toBe('Filé mignon')
    expect(first.get('[data-part="item-cmv"]').text()).toBe('R$ 365,00')
    expect(first.get('[data-part="item-opening"]').text()).toBe('R$ 400,00')
    expect(first.get('[data-part="item-entries"]').text()).toBe('R$ 80,00')
    expect(first.get('[data-part="item-closing"]').text()).toBe('R$ 115,00')
    expect(cards[1]!.text()).toContain('Produzido')
    expect(cards[3]!.get('[data-part="item-surplus"]').text()).toBe('Sobra')
    expect(cards[3]!.get('[data-part="item-cmv"]').text()).toBe('R$ -5,00')
  })

  it('closes the phone list with the totals of the cycle', async () => {
    // Responsive review 2026-12-14
    mockScreenWidth(390)
    await mountTable()

    const totals = wrapper!.findAll('[data-part="card"]').at(-1)!
    expect(totals.text()).toContain('Total do ciclo')
    expect(totals.get('[data-part="total-opening"]').text()).toBe('R$ 927,70')
    expect(totals.get('[data-part="total-entries"]').text()).toBe('R$ 80,00')
    expect(totals.get('[data-part="total-closing"]').text()).toBe('R$ 232,00')
    expect(totals.get('[data-part="total-cmv"]').text()).toBe('R$ 775,70')
  })
})
