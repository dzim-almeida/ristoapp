import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { afterEach, describe, expect, it } from 'vitest'
import { type Component, h, ref } from 'vue'

import { BaseTooltipProvider } from '@/shared/components'

import type { CloseFeedback } from '../composables/useCloseOrder'
import { CALDO_ITEM, labelUse, orderDetail, orderItem } from '../fixtures'
import type { LabelUse, Order, OrderItem } from '../types'
import CancelOrderDialog from './CancelOrderDialog.vue'
import CompleteOrderDialog from './CompleteOrderDialog.vue'

let wrapper: VueWrapper | undefined

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
  document.body.innerHTML = ''
})

const ORDER = orderDetail() // planned 15 L
const SEMI: OrderItem = { ...orderItem('tomate'), item: CALDO_ITEM, required_quantity: '1.000' }
const READ = labelUse()

async function openDialog(component: Component, feedback: CloseFeedback | null = null, start: Order = ORDER) {
  const open = ref(false)
  const order = ref(start)
  const emitted: unknown[] = []
  const returned: LabelUse[] = []
  wrapper = mount(
    {
      render: () =>
        h(BaseTooltipProvider, () =>
          h(component, {
            open: open.value,
            order: order.value,
            feedback,
            'onUpdate:open': (next: boolean) => (open.value = next),
            onConfirm: (value: unknown) => emitted.push(value),
            onReturn: (use: LabelUse) => returned.push(use),
          }),
        ),
    },
    { attachTo: document.body },
  )
  open.value = true
  await flushPromises()
  return { emitted, returned, order, dialog: () => document.querySelector<HTMLElement>('[role="dialog"]')! }
}

const button = (label: string) =>
  [...document.querySelectorAll<HTMLButtonElement>('[role="dialog"] button')].find((node) => node.textContent?.trim() === label)

async function click(label: string) {
  button(label)!.click()
  await flushPromises()
}

async function typeYield(value: string) {
  const input = document.querySelector<HTMLInputElement>('[role="dialog"] input[name="actualQuantity"]')!
  input.value = value
  input.dispatchEvent(new Event('input'))
  input.dispatchEvent(new Event('change'))
  await flushPromises()
  await chooseWholeLot()
}

/** No portioning comes chosen (F5): the tests that complete a whole lot choose it. */
async function chooseWholeLot() {
  const radio = [...document.querySelectorAll<HTMLButtonElement>('[role="dialog"] [role="radio"]')].find((node) => node.textContent?.trim() === 'Lote inteiro')!
  radio.click()
  await flushPromises()
}

describe('CompleteOrderDialog', () => {
  it('shows the variance of 12 of 15 L without a warning', async () => {
    // Production 06 · case 07
    const { dialog } = await openDialog(CompleteOrderDialog)
    await typeYield('12')

    expect(dialog().querySelector('[data-part="variance"]')!.textContent?.trim()).toBe('Desvio: −20,00%')
    expect(dialog().querySelector('[data-part="yield-warning"]')).toBeNull()
    expect(button('Continuar')).toBeDefined()
  })

  it('warns below and above 20%, then completes after the labels', async () => {
    // Production 06 · cases 08 and 09
    const { dialog, emitted } = await openDialog(CompleteOrderDialog)
    await typeYield('11')
    expect(dialog().querySelector('[data-part="yield-warning"]')!.textContent).toContain('26,67% abaixo do previsto')
    expect(button('Continuar mesmo assim')).toBeDefined()

    await typeYield('19')
    expect(dialog().querySelector('[data-part="yield-warning"]')!.textContent).toContain('26,67% acima do previsto')
    await click('Continuar mesmo assim')
    expect(emitted).toEqual([])
    expect(dialog().textContent).toContain('Confira as etiquetas lidas')
    await click('Conferi, concluir')

    expect(emitted).toEqual([{ actual_quantity: '19.000', portioning: { kind: 'whole' } }])
  })

  it('lists the readings with "Devolver" and takes out the one given back', async () => {
    // Production 21 · case 15
    const { returned, order } = await openDialog(CompleteOrderDialog, null, orderDetail({ items: [SEMI], label_uses: [READ] }))
    await typeYield('15')
    await click('Continuar')

    expect(document.querySelectorAll('[data-part="check-use"]')).toHaveLength(1)
    await click('Devolver')
    expect(returned).toEqual([READ])

    order.value = orderDetail({ items: [SEMI], label_uses: [{ ...READ, remaining_quantity: '0.000', returned_quantity: '0.500' }] })
    await flushPromises()
    expect(document.querySelectorAll('[data-part="check-use"]')).toHaveLength(0)
  })

  it('warns of a semi-prepared item without any reading', async () => {
    // Production 21 · case 16
    const { dialog } = await openDialog(CompleteOrderDialog, null, orderDetail({ items: [SEMI, orderItem('alho')] }))
    await typeYield('15')
    await click('Continuar')

    const unread = dialog().querySelectorAll('[data-part="unread"]')
    expect(unread).toHaveLength(1)
    expect(unread[0]!.textContent).toContain('Caldo Base: nenhuma etiqueta lida')
    expect(unread[0]!.textContent).toContain('Origem não informada')
  })

  it('shows the alert of a refused completion', async () => {
    // Production 06 · case 10
    const { dialog } = await openDialog(CompleteOrderDialog, {
      alert: 'Esta produção não está mais pendente.',
      details: [],
      fields: {},
      closeWith: null,
      notFound: false,
      recipeLink: false,
    })

    expect(dialog().textContent).toContain('Esta produção não está mais pendente.')
  })
})

describe('CancelOrderDialog', () => {
  async function chooseKind(title: string) {
    const card = [...document.querySelectorAll<HTMLElement>('[role="dialog"] [role="radio"]')].find((node) =>
      node.textContent?.includes(title),
    )!
    card.click()
    await flushPromises()
  }

  async function typeJustification(text: string) {
    const area = document.querySelector<HTMLTextAreaElement>('[role="dialog"] textarea[name="justification"]')!
    area.value = text
    area.dispatchEvent(new Event('input'))
    await flushPromises()
  }

  it('keeps confirm off until a card is chosen', async () => {
    // Production 06 · case 11
    await openDialog(CancelOrderDialog)

    expect(button('Cancelar produção')!.disabled).toBe(true)
  })

  it('offers the five causes and warns that the raw items and the labels read become a loss', async () => {
    // Production 06 · case 12; Production 21 · case 19
    const { dialog, emitted } = await openDialog(CancelOrderDialog, null, orderDetail({ items: [orderItem('tomate'), SEMI], label_uses: [READ] }))
    await chooseKind('Houve perda')

    const causes = [...dialog().querySelectorAll('[role="radiogroup"]')].at(-1)!
    expect([...causes.querySelectorAll('[role="radio"]')].map((node) => node.textContent?.trim())).toEqual([
      'Estragou',
      'Queda ou quebra',
      'Contaminação',
      'Erro de preparo',
      'Outro',
    ])
    const notice = dialog().querySelector('[data-part="loss-notice"]')!.textContent
    expect(notice).toContain('O bruto da ficha vira perda declarada')
    expect(notice).toContain('45 kg de Tomate Italiano')
    expect(notice).not.toContain('Caldo Base')
    expect(notice).toContain('A etiqueta já lida conta como perda no relatório.')

    ;[...causes.querySelectorAll<HTMLElement>('[role="radio"]')].find((node) => node.textContent?.trim() === 'Estragou')!.click()
    await typeJustification('Molho azedou na geladeira')
    await click('Registrar perda')

    expect(emitted).toEqual([{ kind: 'loss', category: 'spoiled', justification: 'Molho azedou na geladeira' }])
  })

  it('cancels without use, without the cause', async () => {
    // Production 06 · case 13
    const { dialog, emitted } = await openDialog(CancelOrderDialog)
    await chooseKind('Insumos não usados')
    await typeJustification('  Ajuste de quantidade no planejamento  ')

    expect(dialog().textContent).not.toContain('Causa da perda')
    await click('Cancelar produção')

    expect(emitted).toEqual([{ kind: 'unused', justification: 'Ajuste de quantidade no planejamento' }])
  })

  it('asks to give the readings back before cancelling without use', async () => {
    // Production 21 · case 17
    const { dialog, returned, order } = await openDialog(CancelOrderDialog, null, orderDetail({ items: [SEMI], label_uses: [READ] }))
    await chooseKind('Insumos não usados')
    await typeJustification('Ajuste de quantidade no planejamento')

    expect(dialog().querySelector('[data-part="return-first"]')!.textContent).toContain('Devolva antes a etiqueta lida nesta OP')
    expect(button('Cancelar produção')!.disabled).toBe(true)
    await click('Devolver')
    expect(returned).toEqual([READ])

    order.value = orderDetail({ items: [SEMI], label_uses: [{ ...READ, remaining_quantity: '0.000', returned_quantity: '0.500' }] })
    await flushPromises()
    expect(dialog().querySelector('[data-part="return-first"]')).toBeNull()
    expect(button('Cancelar produção')!.disabled).toBe(false)
  })
})
