import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { afterEach, describe, expect, it } from 'vitest'
import { h } from 'vue'
import { createMemoryHistory, createRouter } from 'vue-router'

import { BaseTooltipProvider } from '@/shared/components'

import { CALDO_ITEM, COMPLETED_DETAIL, COMPLETED_FOR_COOK, lotRef, orderDetail, orderItem, UNUSED_DETAIL } from '../fixtures'
import type { Order, OrderItem, OrderLot } from '../types'
import OrderCostCard from './OrderCostCard.vue'
import OrderHeader from './OrderHeader.vue'
import OrderItemsTable from './OrderItemsTable.vue'
import OrderCancellationInfo from './OrderCancellationInfo.vue'
import OrderLotCard from './OrderLotCard.vue'
import OrderYieldCard from './OrderYieldCard.vue'

let wrapper: VueWrapper | undefined

const ORDER_LOT: OrderLot = {
  id: '7d0f3c4e-1a2b-4c5d-8e9f-0a1b2c3d4e5f',
  code: 'OP-2026-084',
  expires_at: '2026-11-01T19:30:00Z',
  status: 'valid',
  conservation_mode: { name: 'Refrigerado', temperature_range: 'até 4 °C', shelf_life: { value: 3, unit: 'days', hours: 72 } },
  label_count: 5,
  balance: '10.500',
  limited_by: null,
  origin_unlotted: false,
  origin_corrected: false,
}

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
})

async function mountTable(order: Order, showValues: boolean) {
  const router = createRouter({
    history: createMemoryHistory(),
    routes: [
      { path: '/', component: { render: () => null } },
      { path: '/movimentacoes', name: 'movimentacoes', component: { render: () => null } },
    ],
  })
  await router.push('/')
  wrapper = mount({ render: () => h(BaseTooltipProvider, () => h(OrderItemsTable, { order, showValues })) }, { global: { plugins: [router] } })
  await flushPromises()
  return wrapper
}

const headers = () => wrapper!.findAll('thead th').map((cell) => cell.text())

const caldo = (fields: Partial<OrderItem> = {}): OrderItem => ({ ...orderItem('tomate'), item: CALDO_ITEM, required_quantity: '1.000', ...fields })

describe('OrderItemsTable', () => {
  it('shows the items of a pending order with no reading column and no "Ler etiquetas" (Production 23 case 05)', async () => {
    // Production 23 §1.1 and §10.1: nothing is read inside the order
    const read = caldo({ read_quantity: null, use_first: [lotRef('OP-2026-077', '2026-11-05T12:00:00Z', '77')] })
    await mountTable(orderDetail({ items: [read, orderItem('alho')] }), true)

    expect(headers()).toEqual(['Insumo', 'Quantidade da receita', 'Usar primeiro'])
    expect(wrapper!.text()).not.toContain('Ler etiquetas')
    expect(wrapper!.text()).not.toContain('Nenhuma ainda')
    expect(wrapper!.get('[data-part="use-first"]').text()).toBe('OP-2026-077 vence 05/11')
    expect(wrapper!.get('[data-part="no-reservation"]').text()).toBe(
      'A produção não reserva nem baixa nada. O bruto só sai do estoque na contagem; o semi-preparado sai na leitura da etiqueta.',
    )
  })

  it('shows the estimate, what was read and the cost of the recipe, the cost for admin and stockist only', async () => {
    // Production 06 · case 04; Production 21 · case 14
    await mountTable(COMPLETED_DETAIL, true)
    expect(headers()).toEqual(['Insumo', 'Estimado da ficha', 'Lido na OP', 'Custo da ficha'])
    expect(wrapper!.findAll('[data-part="value"]').map((cell) => cell.text())).toEqual(['R$ 360,00', 'R$ 22,50'])
    expect(wrapper!.text()).toContain('R$ 8,00 / kg')
    wrapper!.unmount()

    await mountTable(COMPLETED_FOR_COOK, false)
    expect(headers()).toEqual(['Insumo', 'Estimado da ficha', 'Lido na OP'])
    expect(wrapper!.find('[data-part="value"]').exists()).toBe(false)
  })

  it('says "Origem não informada" for a semi-prepared item completed without any reading', async () => {
    await mountTable({ ...COMPLETED_DETAIL, items: [caldo()] }, true)

    expect(wrapper!.get('[data-part="read"]').text()).toBe('Origem não informada')
  })

  it('says nothing left the stock on an order cancelled without use', async () => {
    // Production 06 · case 05
    await mountTable(UNUSED_DETAIL, true)

    expect(headers()).toEqual(['Insumo', 'Quantidade da receita'])
    expect(wrapper!.get('[data-part="items-footer"]').text()).toBe('Nenhum insumo saiu do estoque.')
  })
})

describe('OrderCancellationInfo', () => {
  it('names the raw items the ledger did not have, without quantities (Production 23 case 04)', async () => {
    // Production 23 §10.2 and decision 122
    wrapper = mount(OrderCancellationInfo, {
      props: {
        order: orderDetail({
          status: 'cancelled',
          cancel_kind: 'loss',
          loss_category: 'spoiled',
          justification: 'Molho azedou na geladeira',
          loss_short: [
            { id: '1a2b3c4d-5e6f-4a7b-8c9d-0e1f2a3b4c10', name: 'Massa fresca' },
            { id: '1a2b3c4d-5e6f-4a7b-8c9d-0e1f2a3b4c11', name: 'Queijo muçarela' },
          ],
        }),
      },
    })

    const alert = wrapper.get('[data-part="loss-short"]').text()
    expect(alert).toContain(
      'A perda foi registrada até o estoque que havia. Não havia estoque registrado de: Massa fresca e Queijo muçarela. A diferença aparece na próxima contagem.',
    )
    expect(alert).not.toMatch(/\d+[,.]\d+ ?(kg|g|l|ml|un)/)
  })

  it('shows no warning when the loss had all the stock', () => {
    wrapper = mount(OrderCancellationInfo, { props: { order: orderDetail({ status: 'cancelled', cancel_kind: 'loss', loss_short: [] }) } })

    expect(wrapper.find('[data-part="loss-short"]').exists()).toBe(false)
  })
})

describe('origin corrected and missing cost', () => {
  it('marks the corrected origin with its notice and the incomplete cost', async () => {
    // Production 21 · case 13
    const order: Order = { ...COMPLETED_DETAIL, real_missing_cost: true, lot: { ...ORDER_LOT, origin_corrected: true } }
    const router = createRouter({ history: createMemoryHistory(), routes: [{ path: '/', component: { render: () => null } }] })
    await router.push('/')
    wrapper = mount({ render: () => h(BaseTooltipProvider, () => h(OrderHeader, { order, now: new Date('2026-10-29T20:00:00Z') })) }, {
      global: { plugins: [router] },
    })

    expect(wrapper.get('[data-part="origin-corrected"]').text()).toContain('Origem corrigida')
    // The order no longer carries its readings (Production 23 §7): the notice text is gone with them
    expect(wrapper.find('[data-part="correction-notice"]').exists()).toBe(false)
    wrapper.unmount()

    wrapper = mount(OrderCostCard, { props: { order } })
    expect(wrapper.get('[data-part="real-missing-cost"]').text()).toBe('Custo incompleto: algum insumo está sem custo e contou como zero.')
  })

  it('shows the lot to the cook without the balance', () => {
    // Production 21 · case 14
    wrapper = mount(OrderLotCard, { props: { lot: ORDER_LOT, unit: 'l' }, global: { stubs: { RouterLink: true } } })
    expect(wrapper.get('[data-part="lot-balance"]').text()).toBe('10,5 L · 5 etiquetas')
    wrapper.unmount()

    const { balance: _balance, ...forCook } = ORDER_LOT
    wrapper = mount(OrderLotCard, { props: { lot: forCook, unit: 'l' }, global: { stubs: { RouterLink: true } } })
    expect(wrapper.get('[data-part="lot-balance"]').text()).toBe('5 etiquetas')
  })
})

describe('OrderYieldCard', () => {
  it('shows the yield and its variance, amber only below −20%', () => {
    // Production 06 · case 06
    wrapper = mount(OrderYieldCard, { props: { order: COMPLETED_DETAIL } })
    expect(wrapper.text()).toContain('Rendido')
    expect(wrapper.text()).toContain('10,5 L')
    expect(wrapper.get('[data-part="variance"]').text()).toBe('Foi 70% do previsto')
    expect(wrapper.get('[data-part="variance"]').classes()).toContain('text-amber')
    wrapper.unmount()

    wrapper = mount(OrderYieldCard, {
      props: { order: { ...COMPLETED_DETAIL, actual_quantity: '12.000', yield_variance_percent: '-20.00', low_yield: false } },
    })
    expect(wrapper.get('[data-part="variance"]').text()).toBe('Foi 80% do previsto')
    expect(wrapper.get('[data-part="variance"]').classes()).not.toContain('text-amber')
  })

  it.each([
    ['0.00', 'Foi 100% do previsto'],
    ['-7.50', 'Foi 92,5% do previsto'],
    ['5.00', 'Foi 105% do previsto'],
    ['-66.67', 'Foi 33,33% do previsto'],
  ])('tells how much of the planned yield came out (%s)', (variance, text) => {
    // Production 15 · cases 1 to 4 (review R20): "0,00% do previsto" read as an error
    wrapper = mount(OrderYieldCard, { props: { order: { ...COMPLETED_DETAIL, yield_variance_percent: variance, low_yield: false } } })

    expect(wrapper.get('[data-part="variance"]').text()).toBe(text)
  })
})
