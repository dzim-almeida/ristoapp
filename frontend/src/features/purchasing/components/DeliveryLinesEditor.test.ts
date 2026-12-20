import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { afterEach, describe, expect, it } from 'vitest'
import { defineComponent, h } from 'vue'
import { createMemoryHistory, createRouter } from 'vue-router'

import { BaseTooltipProvider } from '@/shared/components'

import { placedPurchase } from '../purchase.fixtures'
import type { DeliveryLineValues, PurchaseItem } from '../types'
import { orderLines } from '../utils'
import { DELIVERY_COLUMNS } from '../constants'
import DeliveryLinesEditor from './DeliveryLinesEditor.vue'

let wrapper: VueWrapper | undefined

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
  document.body.innerHTML = ''
})

const purchase = placedPurchase()
const horta = purchase.orders[2]!
const alvorada = purchase.orders[3]!

async function mountEditor(order = alvorada, props: Record<string, unknown> = {}, items?: PurchaseItem[]) {
  const pending = items ?? orderLines(purchase, order).pending
  const lines: DeliveryLineValues[] = pending.map((each) => ({
    purchaseItemId: each.id,
    missed: false,
    quantity: String(Number(each.quantity)),
    totalValue: '',
  }))
  const router = createRouter({
    history: createMemoryHistory(),
    routes: [
      { path: '/', component: { render: () => null } },
      { path: '/compras/fornecedores/:supplierId', name: 'compras-fornecedor', component: { render: () => null } },
    ],
  })
  await router.push('/')
  const Shell = defineComponent({
    setup: () => () => h(BaseTooltipProvider, () => h(DeliveryLinesEditor, { order, items: pending, lines, ...props })),
  })
  wrapper = mount(Shell, { attachTo: document.body, global: { plugins: [router] } })
  await flushPromises()
  return { editor: wrapper.findComponent(DeliveryLinesEditor), lines, pending }
}

const button = (label: string) => [...document.body.querySelectorAll('button')].find((node) => node.textContent?.trim() === label) as HTMLButtonElement | undefined
describe('DeliveryLinesEditor (Purchasing 08 §9.5)', () => {
  it('names the columns once over the rows, and each row says how much was ordered', async () => {
    const { pending } = await mountEditor()

    const header = document.querySelector('[data-part="columns"]')!
    expect([...header.querySelectorAll('span')].map((each) => each.textContent?.trim())).toEqual(['Insumo', 'Quantidade recebida', 'Valor total pago (R$)', 'Situação'])
    expect(header.className).toContain(DELIVERY_COLUMNS)
    expect(document.querySelector(`[data-key="${pending[0]!.id}"] > div`)!.className).toContain(DELIVERY_COLUMNS)
    expect(document.querySelector(`[data-key="${pending[0]!.id}"]`)!.textContent).toContain('Pedido: 24 un')
  })

  it('keeps the labels over the fields on a phone, with no header', async () => {
    const { pending } = await mountEditor(alvorada, { phone: true })

    expect(document.querySelector('[data-part="columns"]')).toBeNull()
    const label = document.querySelector(`[data-key="${pending[0]!.id}"] label`)!
    expect(label.className).not.toContain('sr-only')
  })


  it('prefills the ordered quantity with the unit suffix and leaves the value blank', async () => {
    // case 39
    const { pending } = await mountEditor()
    const id = pending[0]!.id

    expect(document.querySelector<HTMLInputElement>(`input[name="quantity-${id}"]`)!.value).toBe('24')
    expect(document.querySelector<HTMLInputElement>(`input[name="value-${id}"]`)!.value).toBe('')
    expect(document.querySelector(`[data-key="${id}"]`)!.textContent).toContain('un')
  })

  it('disables the fields of a "Não veio" line and says it stays pending', async () => {
    // case 40
    const pending = orderLines(purchase, alvorada).pending
    await mountEditor(alvorada, { lines: [{ purchaseItemId: pending[0]!.id, missed: true, quantity: '24', totalValue: '' }] })

    expect(document.body.textContent).toContain('Fica pendente para outra entrega.')
    expect(document.querySelector<HTMLInputElement>(`input[name="quantity-${pending[0]!.id}"]`)!.disabled).toBe(true)
    expect(document.querySelector<HTMLInputElement>(`input[name="value-${pending[0]!.id}"]`)!.disabled).toBe(true)
    expect(document.querySelector(`[aria-label="Não veio: ${pending[0]!.item.name}"]`)).toBeTruthy()
  })

  it('totals the typed values of the lines that came', async () => {
    // case 41
    await mountEditor(alvorada, {
      lines: [{ purchaseItemId: orderLines(purchase, alvorada).pending[0]!.id, missed: false, quantity: '24', totalValue: '84.50' }],
    })

    expect(document.querySelector('[data-part="delivery-total"]')!.textContent).toContain('84,50')
  })

  it('marks the line and focuses the first field on an error, and emits "register" without one', async () => {
    // case 42
    const { editor, pending } = await mountEditor()

    button('Registrar entrega')!.click()
    await flushPromises()

    expect(editor.emitted('register')).toBeUndefined()
    expect(document.body.textContent).toContain('Informe o valor total pago.')
    expect(document.activeElement).toBe(document.querySelector(`input[name="value-${pending[0]!.id}"]`))
    wrapper!.unmount()

    const ok = await mountEditor(alvorada, {
      lines: [{ purchaseItemId: pending[0]!.id, missed: false, quantity: '24', totalValue: '84.00' }],
    })
    button('Registrar entrega')!.click()
    await flushPromises()
    expect(ok.editor.emitted('register')).toHaveLength(1)
  })

  it('warns about an inactive supplier with "Ir para Fornecedores" and "Receber sem fornecedor" marked', async () => {
    // case 43
    await mountEditor({ ...horta, supplier: { ...horta.supplier!, is_active: false } }, { withoutSupplier: true })

    expect(document.body.textContent).toContain('Este fornecedor está inativo.')
    expect(button('Ir para Fornecedores')).toBeTruthy()
    expect(document.body.textContent).toContain('Receber sem fornecedor')
  })

  it('names the unlinked item when the API refuses with SUPPLIER_NOT_LINKED', async () => {
    const { pending } = await mountEditor(alvorada, { supplierProblem: 'not_linked', problemItemId: orderLines(purchase, alvorada).pending[0]!.id })
    expect(document.body.textContent).toContain(`Este fornecedor não está mais vinculado a ${pending[0]!.item.name}.`)
  })
})
