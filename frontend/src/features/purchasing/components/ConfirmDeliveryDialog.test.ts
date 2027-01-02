import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { defineComponent, h, reactive } from 'vue'

import { useAuthStore } from '@/features/auth/store'
import { BaseTooltipProvider } from '@/shared/components'

import { placedPurchase } from '../purchase.fixtures'
import type { DeliveryLineValues, PurchaseItem } from '../types'
import { orderLines } from '../utils'
import ConfirmDeliveryDialog from './ConfirmDeliveryDialog.vue'

let wrapper: VueWrapper | undefined
let props: Record<string, unknown>
let confirmed: { date: string; time: string }[]

beforeEach(() => {
  setActivePinia(createPinia())
  useAuthStore().setSession({
    access_token: 't',
    token_type: 'bearer',
    user: { id: '99999999-9999-4999-8999-999999999999', name: 'Rafael Souza', email: 'rafael@ristoapp.com.br' },
    company: { id: '7d9b6264-b522-4ef8-a28a-8141443f8c85', trade_name: 'Matriz', role: 'admin', is_owner: false },
  })
})

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
  document.body.innerHTML = ''
  vi.useRealTimers()
})

const purchase = placedPurchase()
const alvorada = purchase.orders[3]!
const none = purchase.orders[1]!

function extra(count: number): { items: PurchaseItem[]; lines: DeliveryLineValues[] } {
  const base = purchase.items[1]!
  const items = Array.from({ length: count }, (_, index) => ({ ...base, id: `cccccccc-cccc-4ccc-8ccc-cccccccc${String(index).padStart(4, '0')}`, item: { ...base.item, name: `Insumo ${index + 1}` } }))
  const lines = items.map((each, index) => ({ purchaseItemId: each.id, missed: index >= count - 2, quantity: '3', totalValue: '10.00' }))
  return { items, lines }
}

async function mountDialog(initial: Record<string, unknown> = {}) {
  const pending = orderLines(purchase, alvorada).pending
  const lines: DeliveryLineValues[] = pending.map((each) => ({ purchaseItemId: each.id, missed: false, quantity: '24', totalValue: '84.00' }))
  confirmed = []
  props = reactive({ open: true, order: alvorada, items: pending, lines, ...initial })
  const Shell = defineComponent({
    setup: () => () =>
      h(BaseTooltipProvider, () =>
        h(ConfirmDeliveryDialog, {
          ...props,
          'onUpdate:open': (value: boolean) => (props.open = value),
          onConfirm: (when: { date: string; time: string }) => confirmed.push(when),
        } as never),
      ),
  })
  wrapper = mount(Shell, { attachTo: document.body })
  await flushPromises()
  return wrapper
}

const dialog = () => document.querySelector<HTMLElement>('[role="dialog"]')!
const button = (label: string) => [...document.body.querySelectorAll('button')].find((node) => node.textContent?.trim() === label) as HTMLButtonElement | undefined

describe('ConfirmDeliveryDialog (Purchasing 08 §9.6)', () => {
  it('names the supplier, lists what came and, at the end, what is pending, with the total', async () => {
    // case 44
    const pending = orderLines(purchase, alvorada).pending
    await mountDialog({
      items: [...pending, { ...pending[0]!, id: 'cccccccc-cccc-4ccc-8ccc-ccccccccc999', item: { ...pending[0]!.item, name: 'Sal' } }],
      lines: [
        { purchaseItemId: pending[0]!.id, missed: false, quantity: '24', totalValue: '84.00' },
        { purchaseItemId: 'cccccccc-cccc-4ccc-8ccc-ccccccccc999', missed: true, quantity: '1', totalValue: '' },
      ],
    })

    expect(dialog().querySelector('[data-part="intro"]')!.textContent).toBe('Confira a entrega de Alvorada antes de lançar no estoque.')
    expect(dialog().querySelector('[data-part="came"]')!.textContent).toContain('Milho em lata')
    expect(dialog().querySelector('[data-part="came"]')!.textContent).toContain('R$ 84,00')
    const missed = dialog().querySelector('[data-part="missed"]')!
    expect(missed.textContent).toContain('Sal')
    expect(missed.textContent).toContain('Pendente')
    expect(missed.textContent).toContain('—')
    expect(dialog().querySelector('[data-part="total"]')!.textContent).toBe('R$ 84,00')
    expect(dialog().textContent).toContain('Total do recebimento')
  })

  it('with more than 6 lines shows the counter and a scrolling list', async () => {
    // case 45
    const { items, lines } = extra(12)
    await mountDialog({ items, lines })

    expect(dialog().querySelector('[data-part="counter"]')!.textContent).toBe('12 insumos · 2 ficam pendentes')
    expect(dialog().querySelector('[data-part="rows"]')!.getAttribute('data-scroll')).toBe('true')
  })

  it('warns about one and about several pending lines', async () => {
    // case 46
    const one = extra(3)
    one.lines.forEach((line, index) => (line.missed = index === 2))
    await mountDialog({ items: one.items, lines: one.lines })
    expect(dialog().querySelector('[data-part="pending-alert"]')!.textContent).toBe('Insumo 3 continua pendente e pode vir numa próxima entrega.')
    wrapper!.unmount()

    const many = extra(4)
    await mountDialog({ items: many.items, lines: many.lines })
    expect(dialog().querySelector('[data-part="pending-alert"]')!.textContent).toBe('2 insumos continuam pendentes e podem vir numa próxima entrega.')
  })

  it('opens with now in the fields and "Recebido por" the user of the session', async () => {
    // case 47
    vi.useFakeTimers({ now: new Date(2026, 11, 18, 14, 40) })
    await mountDialog({ open: false })
    props.open = true
    await flushPromises()

    expect(document.querySelector<HTMLInputElement>('input[name="delivery-date"]')!.value).toBe('18/12/2026')
    expect(document.querySelector<HTMLInputElement>('input[name="delivery-time"]')!.value).toBe('14:40')
    expect(dialog().querySelector('[data-part="received-by"]')!.textContent).toContain('Recebido por Rafael Souza')
  })

  it('shows an error on the date and does not send when it is in the future', async () => {
    // case 48
    vi.useFakeTimers({ now: new Date(2026, 11, 18, 14, 40) })
    await mountDialog({ open: false })
    props.open = true
    await flushPromises()
    const time = document.querySelector<HTMLInputElement>('input[name="delivery-time"]')!
    time.value = '23:00'
    time.dispatchEvent(new Event('input', { bubbles: true }))
    await flushPromises()

    button('Confirmar entrega')!.click()
    await flushPromises()

    expect(dialog().textContent).toContain('A data do recebimento não pode ser no futuro.')
    expect(confirmed).toHaveLength(0)
  })

  it('"Voltar" closes and keeps the record; "Confirmar entrega" sends', async () => {
    // case 49
    vi.useFakeTimers({ now: new Date(2026, 11, 18, 14, 40) })
    await mountDialog({ open: false })
    props.open = true
    await flushPromises()

    button('Confirmar entrega')!.click()
    await flushPromises()
    expect(confirmed).toEqual([{ date: '18/12/2026', time: '14:40' }])

    button('Voltar')!.click()
    await flushPromises()
    expect(props.open).toBe(false)
  })

  it('writes the "sem fornecedor" text and the intro of the Pedido without supplier', async () => {
    await mountDialog({ order: none, withoutSupplier: true })

    expect(dialog().querySelector('[data-part="intro"]')!.textContent).toBe('Confira a entrega dos insumos sem fornecedor antes de lançar no estoque.')
    expect(dialog().querySelector('[data-part="without-supplier"]')!.textContent).toContain('Recebido sem fornecedor')
  })
})
