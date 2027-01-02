import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeEach, describe, expect, it } from 'vitest'
import { h, nextTick } from 'vue'
import { createMemoryHistory, createRouter } from 'vue-router'

import { useAuthStore } from '@/features/auth/store'
import { BaseTooltipProvider } from '@/shared/components'

import { LOW_YIELD, orderDetail, PENDING, PRODUCTION_TEST_ROUTES } from '../fixtures'
import CancelOrderForm from './CancelOrderForm.vue'
import CompleteOrderForm from './CompleteOrderForm.vue'
import OperatorCard from './OperatorCard.vue'
import OrdersTable from './OrdersTable.vue'

let wrapper: VueWrapper | undefined

/** The admin of the app: the write actions of the menus show (Production 23 §1.5). */
function adminSession() {
  setActivePinia(createPinia())
  useAuthStore().setSession({
    access_token: 't',
    token_type: 'bearer',
    user: { id: '99999999-9999-4999-8999-999999999999', name: 'Rafael Souza', email: 'rafael@ristoapp.com.br' },
    company: { id: '7d9b6264-b522-4ef8-a28a-8141443f8c85', trade_name: 'Restaurante Bella Massa', role: 'admin', is_owner: false },
  })
}

beforeEach(() => adminSession())

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
  document.body.innerHTML = ''
})

describe('OperatorCard', () => {
  it('shows the responsible of a closed order with its own description', () => {
    // Production 18 · case 1
    wrapper = mount(OperatorCard, {
      props: { name: 'Bruno Costa', description: 'Quem encerrou a ordem, ou quem abriu enquanto ela está pendente' },
    })
    expect(wrapper.text()).toContain('Bruno Costa')
    expect(wrapper.text()).toContain('Quem encerrou a ordem, ou quem abriu enquanto ela está pendente')
    expect(wrapper.text()).not.toMatch(/Administrador|Cozinheiro|Estoquista/) // no role for a responsible
  })

  it('keeps the signed-in user and the role of a new order as before', () => {
    wrapper = mount(OperatorCard, { props: { name: 'Rafael Souza', role: 'admin' } })
    expect(wrapper.text()).toContain('Identificação do operador autenticado, registrada na ordem de produção')
    expect(wrapper.text()).toContain('Rafael Souza')
  })
})

describe('OrdersTable', () => {
  it('has the "Responsável" column with the responsible of each order', async () => {
    // Production 18 · case 2
    const router = createRouter({
      history: createMemoryHistory(),
      routes: PRODUCTION_TEST_ROUTES.map(([path, name]) => ({ path, name, component: { render: () => null } })),
    })
    await router.push('/producao')
    const closed = { ...LOW_YIELD, author_name: 'Juliana Prado', responsible_name: 'Bruno Costa' }
    wrapper = mount({ render: () => h(BaseTooltipProvider, () => h(OrdersTable, { orders: [PENDING, closed], now: new Date('2026-10-29T18:30:00Z') })) }, {
      attachTo: document.body,
      global: { plugins: [router] },
    })

    expect([...document.querySelectorAll('thead th')].map((cell) => cell.textContent?.trim())).toContain('Responsável')
    const rows = wrapper.findAll('tbody tr')
    expect(rows[0]!.text()).toContain('Rafael Souza')
    expect(rows[1]!.text()).toContain('Bruno Costa')
    expect(rows[1]!.text()).not.toContain('Juliana Prado')
  })
})

describe('CompleteOrderForm', () => {
  it('emits the validated yield, mode and portioning, without a dialog', async () => {
    // Production 18 · case 3
    const order = orderDetail()
    wrapper = mount(CompleteOrderForm, { props: { order }, attachTo: document.body })
    const input = wrapper.get<HTMLInputElement>('input[name="actualQuantity"]')
    input.element.value = '14'
    await input.trigger('input')
    await input.trigger('change')
    await wrapper.findAll('[role="radio"]')[0]!.trigger('click')

    ;(wrapper.vm as unknown as { submit: () => void }).submit()
    await nextTick()

    const [[payload]] = wrapper.emitted('confirm') as [[Record<string, unknown>]]
    expect(payload).toMatchObject({ actual_quantity: '14.000', portioning: { kind: 'whole' } })
    if (order.shelf_lives[0]) expect(payload.conservation_mode_id).toBe(order.shelf_lives[0].conservation_mode_id)
  })

  it('starts with no portioning chosen and emits nothing until the cook chooses it', async () => {
    // Verification 2026-12-04, F5: no default, so a distracted click does not make an unportioned lot
    wrapper = mount(CompleteOrderForm, { props: { order: orderDetail() }, attachTo: document.body })
    const input = wrapper.get<HTMLInputElement>('input[name="actualQuantity"]')
    input.element.value = '14'
    await input.trigger('input')
    await input.trigger('change')
    const radios = () => wrapper!.findAll('[role="radio"]')
    expect(radios().map((radio) => radio.attributes('aria-checked'))).toEqual(['false', 'false'])

    ;(wrapper.vm as unknown as { submit: () => void }).submit()
    await nextTick()
    expect(wrapper.emitted('confirm')).toBeUndefined()
    expect(wrapper.get('[data-part="portioning-error"]').text()).toBe('Escolha "Lote inteiro" ou "Porcionar".')

    await radios()[0]!.trigger('click')
    ;(wrapper.vm as unknown as { submit: () => void }).submit()
    await nextTick()
    expect(wrapper.find('[data-part="portioning-error"]').exists()).toBe(false)
    expect(wrapper.emitted('confirm')).toEqual([[expect.objectContaining({ portioning: { kind: 'whole' } })]])
  })

  it('emits nothing without the yield', async () => {
    wrapper = mount(CompleteOrderForm, { props: { order: orderDetail() }, attachTo: document.body })
    ;(wrapper.vm as unknown as { submit: () => void }).submit()
    await nextTick()
    expect(wrapper.emitted('confirm')).toBeUndefined()
  })
})

describe('CancelOrderForm', () => {
  async function choose(kind: 'unused' | 'loss') {
    const radio = document.querySelector<HTMLElement>(`[role="radio"][value="${kind}"], [data-value="${kind}"], input[value="${kind}"]`)
    radio?.click()
    await flushPromises()
  }

  async function justify(text: string) {
    const area = document.querySelector<HTMLTextAreaElement>('textarea[name="justification"]')!
    area.value = text
    area.dispatchEvent(new Event('input'))
    await flushPromises()
  }

  it('emits the kind and the justification', async () => {
    // Production 18 · case 4
    wrapper = mount(CancelOrderForm, { attachTo: document.body })
    await choose('unused')
    await justify('Ajuste de quantidade no planejamento')

    ;(wrapper.vm as unknown as { submit: () => void }).submit()
    await nextTick()

    expect(wrapper.emitted('confirm')).toEqual([[{ kind: 'unused', justification: 'Ajuste de quantidade no planejamento' }]])
  })

  it('shows the error of a short justification and emits nothing', async () => {
    // Production 18 · case 4
    wrapper = mount(CancelOrderForm, { attachTo: document.body })
    await choose('unused')
    await justify('curta')

    ;(wrapper.vm as unknown as { submit: () => void }).submit()
    await flushPromises()

    expect(wrapper.emitted('confirm')).toBeUndefined()
    expect(document.body.textContent).toMatch(/10 caracteres/)
  })
})
