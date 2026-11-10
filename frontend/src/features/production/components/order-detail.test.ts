import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { afterEach, describe, expect, it } from 'vitest'
import { h } from 'vue'
import { createMemoryHistory, createRouter } from 'vue-router'

import { BaseTooltipProvider } from '@/shared/components'

import { COMPLETED_DETAIL, COMPLETED_FOR_COOK, orderDetail, orderItem, UNUSED_DETAIL } from '../fixtures'
import type { Order } from '../types'
import OrderItemsTable from './OrderItemsTable.vue'
import OrderYieldCard from './OrderYieldCard.vue'

let wrapper: VueWrapper | undefined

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

describe('OrderItemsTable', () => {
  it('marks a pending item short of stock and asks for attention', async () => {
    // Production 06 · case 03
    await mountTable(orderDetail({ items: [orderItem('tomate', { balance_quantity: '40.000', status: 'partial' }), orderItem('alho')] }), true)

    const [tomate] = wrapper!.findAll('tbody tr')
    expect(headers()).toEqual(['Insumo', 'Qtd. necessária', 'Saldo em estoque', 'Status estoque'])
    expect(tomate!.get('[data-part="balance"]').classes()).toContain('text-danger-text')
    expect(tomate!.text()).toContain('Parcial')
    const footer = wrapper!.get('[data-part="items-footer"]').text()
    expect(footer).toContain('Há 1 insumo com saldo insuficiente ou parcial para esta produção.')
    expect(footer).toContain('Atenção necessária')
  })

  it('shows the posted quantities, with the values for the admin only', async () => {
    // Production 06 · case 04
    await mountTable(COMPLETED_DETAIL, true)
    expect(headers()).toEqual(['Insumo', 'Qtd. baixada', 'Valor'])
    expect(wrapper!.findAll('[data-part="value"]').map((cell) => cell.text())).toEqual(['R$ 360,00', 'R$ 22,50'])
    expect(wrapper!.text()).toContain('R$ 8,00 / kg')
    wrapper!.unmount()

    await mountTable(COMPLETED_FOR_COOK, false)
    expect(headers()).toEqual(['Insumo', 'Qtd. baixada'])
    expect(wrapper!.find('[data-part="value"]').exists()).toBe(false)
  })

  it('says the reservation was released on an order cancelled without use', async () => {
    // Production 06 · case 05
    await mountTable(UNUSED_DETAIL, true)

    expect(headers()).toEqual(['Insumo', 'Qtd. reservada'])
    expect(wrapper!.get('[data-part="items-footer"]').text()).toBe('A reserva foi liberada. Nenhum insumo foi baixado.')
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
