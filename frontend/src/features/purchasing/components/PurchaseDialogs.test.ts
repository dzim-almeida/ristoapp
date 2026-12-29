import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { afterEach, describe, expect, it } from 'vitest'
import { defineComponent, h, reactive, type Component } from 'vue'

import { BaseTooltipProvider } from '@/shared/components'

import { cancelledPurchase, closedPurchase, placedPurchase } from '../purchase.fixtures'
import type { ActionFeedback } from '../types'
import { canCancel, canClose, pendingLines } from '../utils'
import CancelPurchaseDialog from './CancelPurchaseDialog.vue'
import ClosePurchaseDialog from './ClosePurchaseDialog.vue'
import PurchaseActionsBar from './PurchaseActionsBar.vue'

let wrapper: VueWrapper | undefined
let props: Record<string, unknown>
let sent: string[]

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
  document.body.innerHTML = ''
})

async function mountComponent(component: Component, initial: Record<string, unknown>) {
  sent = []
  props = reactive({ open: true, ...initial })
  const Shell = defineComponent({
    setup: () => () =>
      h(BaseTooltipProvider, () =>
        h(component, {
          ...props,
          'onUpdate:open': (value: boolean) => (props.open = value),
          onConfirm: (reason: string) => sent.push(reason),
          ...(component === PurchaseActionsBar ? { onClose: () => sent.push('bar:close'), onCancel: () => sent.push('bar:cancel') } : {}),
        } as never),
      ),
  })
  wrapper = mount(Shell, { attachTo: document.body })
  await flushPromises()
}

const dialog = () => document.querySelector<HTMLElement>('[role="dialog"]')!
const button = (label: string) => [...document.body.querySelectorAll('button')].find((node) => node.textContent?.trim() === label) as HTMLButtonElement | undefined
const type = async (value: string) => {
  const area = document.querySelector<HTMLTextAreaElement>('textarea[name="reason"]')!
  area.value = value
  area.dispatchEvent(new Event('input', { bubbles: true }))
  await flushPromises()
}

const feedback = (fields: Partial<ActionFeedback> = {}): ActionFeedback => ({ alert: null, fields: {}, gone: null, supplierProblem: false, notFound: false, ...fields })

describe('ClosePurchaseDialog and CancelPurchaseDialog (Purchasing 09 §9.2, §9.3)', () => {
  it('says how many lines are pending (plural and singular), lists the supplier and shows the placeholder', async () => {
    // case 21
    const lines = pendingLines(placedPurchase())
    await mountComponent(ClosePurchaseDialog, { lines })

    expect(dialog().querySelector('[data-part="intro"]')!.textContent).toBe(
      'Ainda há 3 insumos pendentes. Ao concluir, eles são cancelados e a compra fecha com o que já foi recebido.',
    )
    expect(dialog().querySelector('[data-part="pending-rows"]')!.textContent).toContain('Sem fornecedor')
    expect(dialog().querySelector('[data-part="pending-rows"]')!.textContent).toContain('Horta Verde')
    expect(document.querySelector<HTMLTextAreaElement>('textarea[name="reason"]')!.placeholder).toBe('Ex.: fornecedor sem estoque; compramos em outro lugar')
    wrapper!.unmount()

    await mountComponent(ClosePurchaseDialog, { lines: lines.slice(0, 1) })
    expect(dialog().querySelector('[data-part="intro"]')!.textContent).toBe(
      'Ainda há 1 insumo pendente. Ao concluir, ele é cancelado e a compra fecha com o que já foi recebido.',
    )
  })

  it('does not send without a valid reason and sends the trimmed one with it', async () => {
    // case 22
    await mountComponent(ClosePurchaseDialog, { lines: pendingLines(placedPurchase()) })

    button('Concluir compra')!.click()
    await flushPromises()
    expect(sent).toEqual([])
    expect(dialog().textContent).toContain('Informe o motivo, com pelo menos 10 caracteres.')

    await type('  Fornecedor sem estoque  ')
    button('Concluir compra')!.click()
    await flushPromises()
    expect(sent).toEqual(['Fornecedor sem estoque'])
  })

  it('shows the message of the API on the reason field', async () => {
    // case 23 (the screen closes and reads again on PURCHASE_NOT_PLACED: PurchaseReceive.test.ts)
    await mountComponent(ClosePurchaseDialog, { lines: pendingLines(placedPurchase()), feedback: feedback({ fields: { reason: 'Motivo recusado.' } }) })

    expect(dialog().textContent).toContain('Motivo recusado.')
  })

  it('titles the cancel dialog with the code and asks for the reason', async () => {
    // case 24
    await mountComponent(CancelPurchaseDialog, { code: 'CP-0043' })

    expect(dialog().querySelector('h2')!.textContent).toBe('Cancelar a compra CP-0043?')
    button('Cancelar compra')!.click()
    await flushPromises()
    expect(sent).toEqual([])
    expect(dialog().textContent).toContain('Informe o motivo')

    await type('Comprada por engano')
    button('Cancelar compra')!.click()
    await flushPromises()
    expect(sent).toEqual(['Comprada por engano'])
  })

  it('shows PURCHASE_HAS_RECEIPTS as an alert in the dialog', async () => {
    // case 25
    await mountComponent(CancelPurchaseDialog, { code: 'CP-0043', feedback: feedback({ alert: 'Cancele os recebimentos antes.' }) })

    expect(dialog().textContent).toContain('Cancele os recebimentos antes.')
  })

  it('"Voltar" closes without sending, in both dialogs', async () => {
    // case 26
    await mountComponent(ClosePurchaseDialog, { lines: pendingLines(placedPurchase()) })
    button('Voltar')!.click()
    await flushPromises()
    expect(props.open).toBe(false)
    expect(sent).toEqual([])
    wrapper!.unmount()

    await mountComponent(CancelPurchaseDialog, { code: 'CP-0043' })
    button('Voltar')!.click()
    await flushPromises()
    expect(props.open).toBe(false)
    expect(sent).toEqual([])
  })
})

describe('PurchaseActionsBar (Purchasing 09 §9.1)', () => {
  const barProps = (purchase: ReturnType<typeof placedPurchase>) => ({
    canClose: canClose(purchase),
    cancelVisible: canCancel(purchase).visible,
    cancelEnabled: canCancel(purchase).enabled,
  })

  it('shows both buttons for a placed purchase with pending lines; with an active receipt, "Cancelar compra" waits with a visible hint', async () => {
    // case 27
    await mountComponent(PurchaseActionsBar, barProps(placedPurchase()))
    expect(button('Concluir compra')).toBeTruthy()
    expect(button('Cancelar compra')!.disabled).toBe(true)
    expect(document.querySelector('[data-part="blocked-hint"]')!.textContent).toBe('Cancele os recebimentos antes de cancelar a compra.')
    wrapper!.unmount()

    await mountComponent(PurchaseActionsBar, barProps(placedPurchase({ active_receipts: 0 })))
    expect(button('Cancelar compra')!.disabled).toBe(false)
    button('Cancelar compra')!.click()
    button('Concluir compra')!.click()
    expect(sent).toEqual(['bar:cancel', 'bar:close'])
    wrapper!.unmount()

    await mountComponent(PurchaseActionsBar, barProps(closedPurchase({ active_receipts: 0 })))
    expect(button('Concluir compra')).toBeUndefined()
    expect(button('Cancelar compra')).toBeTruthy()
    wrapper!.unmount()

    await mountComponent(PurchaseActionsBar, barProps(cancelledPurchase()))
    expect(document.querySelector('[data-part="actions-bar"]')).toBeNull()
  })
})
