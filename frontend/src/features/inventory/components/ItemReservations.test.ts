import { mount, type VueWrapper } from '@vue/test-utils'
import { afterEach, describe, expect, it } from 'vitest'
import { createMemoryHistory, createRouter, RouterLink } from 'vue-router'

import type { Item, ItemReservation } from '../types'
import ItemReservations from './ItemReservations.vue'

const reservation = (code: string, quantity: string, id: string): ItemReservation => ({
  origin: 'production',
  reference_id: id,
  reference_code: code,
  quantity,
  created_at: '2026-10-29T16:00:00Z',
})

const FIRST = '0b7a9c1e-2f3d-4a5b-8c6d-7e8f9a0b1c01'
const SECOND = '0b7a9c1e-2f3d-4a5b-8c6d-7e8f9a0b1c02'

function item(fields: Partial<Item>): Item {
  return {
    id: '65fe7946-bb26-4a36-9c59-322acdeb072b',
    name: 'Tomate Italiano',
    sku: null,
    description: null,
    category: { id: '7c0e8a3e-1f5b-4c2a-9d3e-2b1f0a9c8d7e', name: 'Hortifrúti', is_active: true },
    unit: 'kg',
    base_unit: 'g',
    min_stock: '10.000',
    max_stock: '80.000',
    stock: '50.000',
    stock_level: 'ideal',
    average_cost: '8.0000',
    last_purchase_cost: null,
    stock_value: '400.00',
    is_active: true,
    is_newly_created: false,
    reserved_quantity: '0.000',
    free_quantity: '50.000',
    reservations: [],
    kind: 'raw',
    correction_factor: '1.00',
    is_resale: false,
    packages: [],
    created_at: '2026-10-08T17:00:37Z',
    updated_at: '2026-10-08T17:00:37Z',
    ...fields,
  }
}

let wrapper: VueWrapper | undefined

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
})

async function mountBlock(value: Item) {
  const router = createRouter({
    history: createMemoryHistory(),
    routes: [
      { path: '/', component: { render: () => null } },
      { path: '/producao/:orderId', name: 'producao-ordem', component: { render: () => null } },
    ],
  })
  await router.push('/')
  wrapper = mount(ItemReservations, { props: { item: value }, global: { plugins: [router] } })
}

describe('ItemReservations', () => {
  it('shows reserved and free stock and links each order', async () => {
    // Inventory 15 · case 03
    await mountBlock(
      item({
        reserved_quantity: '48.000',
        free_quantity: '2.000',
        reservations: [reservation('OP-2026-084', '45.000', FIRST), reservation('OP-2026-085', '3.000', SECOND)],
      }),
    )

    expect(wrapper!.get('[data-part="totals"]').text()).toBe('Reservado: 48 kg · Livre: 2 kg')
    expect(wrapper!.findAll('[data-part="reservation"]').map((row) => [row.get('a').text(), row.get('span').text()])).toEqual([
      ['OP-2026-084', '45 kg'],
      ['OP-2026-085', '3 kg'],
    ])
    expect(wrapper!.findAllComponents(RouterLink).map((link) => link.props('to'))).toEqual([
      { name: 'producao-ordem', params: { orderId: FIRST } },
      { name: 'producao-ordem', params: { orderId: SECOND } },
    ])
    expect(wrapper!.find('[data-part="below-reserved"]').exists()).toBe(false)
  })

  it('renders nothing without reservations', async () => {
    // Inventory 15 · case 04
    await mountBlock(item({}))

    expect(wrapper!.find('[data-part="reservations"]').exists()).toBe(false)
  })

  it('warns when the balance is below the reserved stock', async () => {
    // Inventory 15 · case 05
    await mountBlock(
      item({
        stock: '40.000',
        reserved_quantity: '45.000',
        free_quantity: '0.000',
        reservations: [reservation('OP-2026-084', '45.000', FIRST)],
      }),
    )

    expect(wrapper!.get('[data-part="totals"]').text()).toBe('Reservado: 45 kg · Livre: 0 kg')
    expect(wrapper!.get('[data-part="below-reserved"]').text()).toBe(
      'O saldo está abaixo do reservado. Confira as ordens pendentes ou lance um Ajuste.',
    )
  })
})
