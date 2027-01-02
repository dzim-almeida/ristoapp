import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeEach, describe, expect, it } from 'vitest'
import { defineComponent, h, reactive, type Component } from 'vue'

import { useAuthStore } from '@/features/auth/store'
import { BaseTooltipProvider } from '@/shared/components'

import { BOX, placedPurchase } from '../purchase.fixtures'
import type { ActionFeedback, PurchaseItem } from '../types'
import CancelReceiptDialog from './CancelReceiptDialog.vue'
import CorrectReceiptDialog from './CorrectReceiptDialog.vue'
import ReceiptActionsMenu from './ReceiptActionsMenu.vue'

let wrapper: VueWrapper | undefined
let props: Record<string, unknown>
let sent: unknown[]

function signIn(role: 'admin' | 'stockist') {
  useAuthStore().setSession({
    access_token: 't',
    token_type: 'bearer',
    user: { id: '99999999-9999-4999-8999-999999999999', name: 'Rafael Souza', email: 'rafael@ristoapp.com.br' },
    company: { id: '7d9b6264-b522-4ef8-a28a-8141443f8c85', trade_name: 'Matriz', role, is_owner: false },
  })
}

beforeEach(() => {
  setActivePinia(createPinia())
  signIn('admin')
})

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
  document.body.innerHTML = ''
})

const flour = placedPurchase().items[0]!

async function mountComponent(component: Component, initial: Record<string, unknown>, listeners: Record<string, (...args: never[]) => void> = {}) {
  sent = []
  props = reactive({ ...(component === ReceiptActionsMenu ? {} : { open: true }), item: flour, ...initial })
  const Shell = defineComponent({
    setup: () => () =>
      h(BaseTooltipProvider, () =>
        h(component, {
          ...props,
          ...(component === ReceiptActionsMenu ? {} : { 'onUpdate:open': (value: boolean) => (props.open = value), onConfirm: (form: unknown) => sent.push(form) }),
          ...listeners,
        } as never),
      ),
  })
  wrapper = mount(Shell, { attachTo: document.body })
  await flushPromises()
}

const dialog = () => document.querySelector<HTMLElement>('[role="dialog"]')!
const button = (label: string) => [...document.body.querySelectorAll('button')].find((node) => node.textContent?.trim() === label) as HTMLButtonElement | undefined
const fill = async (selector: string, value: string) => {
  const field = document.querySelector<HTMLInputElement | HTMLTextAreaElement>(selector)!
  field.value = value
  field.dispatchEvent(new Event('input', { bubbles: true }))
  await flushPromises()
}
const feedback = (fields: Partial<ActionFeedback> = {}): ActionFeedback => ({ alert: null, fields: {}, gone: null, supplierProblem: false, notFound: false, ...fields })

describe('CancelReceiptDialog and CorrectReceiptDialog (Purchasing 09 §9.4, §9.5)', () => {
  it('titles the cancel with the item, summarizes what was received and asks for the reason and the password', async () => {
    // case 28
    await mountComponent(CancelReceiptDialog, {})

    expect(dialog().querySelector('h2')!.textContent).toBe('Cancelar recebimento de Farinha de trigo?')
    expect(dialog().querySelector('[data-part="received"]')!.textContent).toMatch(/Recebido: 8 kg por R\$ 302,40 em \d{2}\/12\/2026 às \d{2}:\d{2}/)
    expect(dialog().querySelector('textarea[name="reason"]')).toBeTruthy()
    expect(dialog().querySelector('input[name="password"]')).toBeTruthy()

    button('Cancelar recebimento')!.click()
    await flushPromises()
    expect(sent).toEqual([])
    expect(dialog().textContent).toContain('Informe a sua senha.')

    await fill('textarea[name="reason"]', 'Entrega recusada na conferência')
    await fill('input[name="password"]', ' Senha 123 ')
    button('Cancelar recebimento')!.click()
    await flushPromises()
    expect(sent).toEqual([{ reason: 'Entrega recusada na conferência', password: ' Senha 123 ' }])
  })

  it('opens the correction with the current receipt and the numbers filled, "Salvar correção" disabled until they change', async () => {
    // case 29
    await mountComponent(CorrectReceiptDialog, {})

    expect(dialog().querySelector('[data-part="current"]')!.textContent).toContain('8 kg por R$ 302,40')
    expect(document.querySelector<HTMLInputElement>('input[name="quantity"]')!.value).toBe('8')
    expect(document.querySelector<HTMLInputElement>('input[name="total-value"]')!.value).toBe('302,40')
    expect(button('Salvar correção')!.disabled).toBe(true)

    await fill('input[name="total-value"]', '280')
    expect(button('Salvar correção')!.disabled).toBe(false)
  })

  it('suffixes the quantity with the unit or the package of the current receipt', async () => {
    // case 30
    await mountComponent(CorrectReceiptDialog, {})
    expect(dialog().textContent).toContain('kg')
    wrapper!.unmount()

    const packaged: PurchaseItem = { ...flour, package: BOX, unit: null, receipt: { ...flour.receipt!, unit: null, package: BOX, quantity: '2.000' } }
    await mountComponent(CorrectReceiptDialog, { item: packaged })
    expect(dialog().textContent).toContain('cx 12 un')
  })

  it('offers "Corrigir sem fornecedor" after a supplier problem', async () => {
    // case 31
    await mountComponent(CorrectReceiptDialog, {})
    expect(dialog().textContent).not.toContain('Corrigir sem fornecedor')
    wrapper!.unmount()

    await mountComponent(CorrectReceiptDialog, { supplierProblem: true, feedback: feedback({ alert: 'Sem vínculo.', supplierProblem: true }) })
    expect(dialog().textContent).toContain('Sem vínculo.')
    expect(dialog().textContent).toContain('Corrigir sem fornecedor: o estoque é corrigido e o preço do fornecedor não muda.')
  })

  it('keeps the reason and the numbers and clears the password after a general error', async () => {
    // case 32
    await mountComponent(CorrectReceiptDialog, {})
    await fill('input[name="total-value"]', '280')
    await fill('textarea[name="reason"]', 'Valor digitado errado')
    await fill('input[name="password"]', 'segredo')

    props.feedback = feedback({ alert: 'O saldo não cobre a correção.' })
    await flushPromises()

    expect(document.querySelector<HTMLInputElement>('input[name="password"]')!.value).toBe('')
    expect(document.querySelector<HTMLTextAreaElement>('textarea[name="reason"]')!.value).toBe('Valor digitado errado')
    expect(document.querySelector<HTMLInputElement>('input[name="total-value"]')!.value).toBe('280,00')
    expect(dialog().textContent).toContain('O saldo não cobre a correção.')
  })

  it('sends the typed form of a correction', async () => {
    await mountComponent(CorrectReceiptDialog, {})
    await fill('input[name="total-value"]', '280')
    await fill('textarea[name="reason"]', 'Valor digitado errado')
    await fill('input[name="password"]', 'segredo')

    button('Salvar correção')!.click()
    await flushPromises()

    expect(sent).toHaveLength(1)
    expect(sent[0]).toMatchObject({ totalValue: '280.00', withoutSupplier: false, reason: 'Valor digitado errado', password: 'segredo' })
    expect(Number((sent[0] as { quantity: string }).quantity)).toBe(8)
  })
})

describe('ReceiptActionsMenu (Purchasing 09 §9.7)', () => {
  it('shows the menu only to the admin and only on a line with an active receipt', async () => {
    // case 33
    await mountComponent(ReceiptActionsMenu, { item: flour })
    expect(document.querySelector('button[aria-label="Ações para Farinha de trigo"]')).toBeTruthy()
    wrapper!.unmount()

    await mountComponent(ReceiptActionsMenu, { item: placedPurchase().items[1]! })
    expect(document.querySelector('button[aria-label^="Ações para"]')).toBeNull()
    wrapper!.unmount()

    signIn('stockist')
    await mountComponent(ReceiptActionsMenu, { item: flour })
    expect(document.querySelector('button[aria-label^="Ações para"]')).toBeNull()
  })

  it('emits the right event for "Corrigir valor" and "Cancelar recebimento"', async () => {
    // case 34
    const events: string[] = []
    await mountComponent(ReceiptActionsMenu, { item: flour }, { onCorrect: () => events.push('correct'), onCancelReceipt: () => events.push('cancel') })

    const open = async () => {
      await wrapper!.get('button[aria-label="Ações para Farinha de trigo"]').trigger('keydown', { key: 'Enter' })
      await flushPromises()
    }
    await open()
    const item = (label: string) => [...document.querySelectorAll<HTMLElement>('[role="menuitem"]')].find((node) => node.textContent?.trim() === label)!
    item('Corrigir valor').click()
    await flushPromises()
    await open()
    item('Cancelar recebimento').click()
    await flushPromises()

    expect(events).toEqual(['correct', 'cancel'])
  })
})
