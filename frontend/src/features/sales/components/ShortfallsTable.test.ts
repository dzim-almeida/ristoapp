import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { afterEach, describe, expect, it } from 'vitest'
import { createMemoryHistory, createRouter } from 'vue-router'

import { STOCK_ITEM_ROUTE_NAME } from '../constants'
import { shortfall, shortfalls } from '../fixtures'
import type { Shortfall } from '../types'
import ShortfallsTable from './ShortfallsTable.vue'

let wrapper: VueWrapper | undefined

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
})

async function mountTable(rows: Shortfall[], filtered = false) {
  const router = createRouter({
    history: createMemoryHistory(),
    routes: [
      { path: '/', component: { render: () => null } },
      { path: '/estoque/insumos/:itemId', name: STOCK_ITEM_ROUTE_NAME, component: { render: () => null } },
    ],
  })
  await router.push('/')
  wrapper = mount(ShortfallsTable, { props: { shortfalls: rows, filtered }, global: { plugins: [router] } })
  await flushPromises()
  return { router }
}

const rowOf = (name: string) => wrapper!.findAll('tbody tr').find((row) => row.text().includes(name))!

describe('ShortfallsTable', () => {
  it('offers the action each row allows', async () => {
    // Sales 15 · case 08
    const { router } = await mountTable(shortfalls())

    const chicken = rowOf('Frango (peito)')
    expect(chicken.findAll('td').slice(1, 5).map((cell) => cell.text())).toEqual(['2,3 kg', '10 kg', 'VD-2026-0071 lançamento', 'SEM SALDO'])
    await chicken.get('[data-part="resolve"]').trigger('click')
    expect(wrapper!.emitted('resolve')?.[0]?.[0]).toMatchObject({ name: 'Frango (peito)' })

    const flour = rowOf('Farinha de trigo')
    expect(flour.get('[data-part="codes"]').text()).toBe('VD-2026-004, VD-2026-007')
    expect(flour.text()).toContain('2 lançamentos')
    expect(flour.find('[data-part="resolve"]').exists()).toBe(true)

    const shrimp = rowOf('Camarão limpo')
    expect(shrimp.find('[data-part="resolve"]').exists()).toBe(false)
    expect(shrimp.get('[data-part="no-balance"]').text()).toBe('Sem saldo para baixar')

    const sauce = rowOf('Molho de tomate rústico')
    expect(sauce.get('[data-part="reason"]').text()).toBe('SÓ LOTE VENCIDO')
    expect(sauce.text()).toContain('Descarte o lote e resolva')
    await sauce.get('[data-part="see-lot"]').trigger('click')
    await flushPromises()
    expect(router.currentRoute.value.name).toBe(STOCK_ITEM_ROUTE_NAME)
    expect(router.currentRoute.value.params.itemId).toBe(shortfalls()[3]!.item_id)
  })

  it('notes a partial coverage and tells the two empty states apart', async () => {
    // Sales 15 · case 09
    await mountTable([shortfall({ coverable: '1.500' })])
    expect(wrapper!.get('[data-part="coverage-note"]').text()).toBe('Cobre 1,5 kg dos 2,3 kg')
    wrapper!.unmount()

    await mountTable([])
    expect(wrapper!.text()).toContain('Nenhuma divergência pendente.')
    expect(wrapper!.text()).toContain('Tudo o que foi vendido já foi baixado.')
    wrapper!.unmount()

    await mountTable([], true)
    expect(wrapper!.text()).toContain('Nenhuma divergência encontrada com esses filtros.')
    await wrapper!.findAll('button').find((node) => node.text() === 'Limpar filtros')!.trigger('click')
    expect(wrapper!.emitted('clearFilters')).toHaveLength(1)
  })
})
