import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { afterEach, describe, expect, it } from 'vitest'
import { type Component, h, ref } from 'vue'

import { BaseTooltipProvider } from '@/shared/components'

import type { CloseFeedback } from '../composables/useCloseOrder'
import { CALDO_ITEM, orderDetail, orderItem } from '../fixtures'
import type { Order, OrderItem } from '../types'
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

async function openDialog(component: Component, feedback: CloseFeedback | null = null, start: Order = ORDER) {
  const open = ref(false)
  const order = ref(start)
  const emitted: unknown[] = []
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
          }),
        ),
    },
    { attachTo: document.body },
  )
  open.value = true
  await flushPromises()
  return { emitted, order, dialog: () => document.querySelector<HTMLElement>('[role="dialog"]')! }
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
  // The check of the labels read is asked only with a semi-prepared item in the recipe (157)
  const check = () => document.querySelector<HTMLInputElement>('[role="dialog"] [data-part="labels-read"] input')!
  async function tickCheck() {
    check().click()
    await flushPromises()
  }

  it('shows the variance of 12 of 15 L without a warning', async () => {
    // Production 06 · case 07
    const { dialog } = await openDialog(CompleteOrderDialog)
    await typeYield('12')
    expect(dialog().querySelector('[data-part="variance"]')!.textContent?.trim()).toBe('Desvio: −20,00%')
    expect(dialog().querySelector('[data-part="yield-warning"]')).toBeNull()
    expect(button('Concluir')).toBeDefined()
  })

  it('warns below and above 20%, then completes without the check when the recipe has no semi-prepared item', async () => {
    // Production 06 · cases 08 and 09; Production 23 case 03
    const { dialog, emitted } = await openDialog(CompleteOrderDialog)
    await typeYield('11')
    expect(dialog().querySelector('[data-part="yield-warning"]')!.textContent).toContain('26,67% abaixo do previsto')
    expect(button('Concluir mesmo assim')).toBeDefined()
    expect(dialog().querySelector('[data-part="labels-read"]')).toBeNull()

    await typeYield('19')
    expect(dialog().querySelector('[data-part="yield-warning"]')!.textContent).toContain('26,67% acima do previsto')
    await click('Concluir mesmo assim')

    expect(emitted).toEqual([{ actual_quantity: '19.000', portioning: { kind: 'whole' } }])
  })

  it('disables "Concluir" with a semi-prepared item until the labels read are confirmed', async () => {
    // Production 23 case 01
    const { dialog, emitted } = await openDialog(CompleteOrderDialog, null, orderDetail({ items: [SEMI] }))
    await typeYield('15')

    expect(dialog().querySelector('[data-part="labels-read"]')!.textContent).toContain('Li as etiquetas dos semi-preparados usados nesta produção.')
    expect(button('Concluir')!.disabled).toBe(true)

    await tickCheck()
    expect(button('Concluir')!.disabled).toBe(false)
    await click('Concluir')

    // Production 23 case 02
    expect(emitted).toEqual([{ actual_quantity: '15.000', portioning: { kind: 'whole' }, labels_read: true }])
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

  it('offers the five causes and warns that the raw items become a loss, without the labels read', async () => {
    // Production 06 · case 12; Production 23 (the readings are no longer in the order)
    const { dialog, emitted } = await openDialog(CancelOrderDialog, null, orderDetail({ items: [orderItem('tomate'), SEMI] }))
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
    expect(notice).not.toContain('etiqueta')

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

  it('cancels without use with no check of the labels read (Production 23 case 04 is in the order detail)', async () => {
    // Production 23 §10.2: no reading to give back before cancelling without use
    const { dialog, emitted } = await openDialog(CancelOrderDialog, null, orderDetail({ items: [SEMI] }))
    await chooseKind('Insumos não usados')
    await typeJustification('Ajuste de quantidade no planejamento')

    expect(dialog().querySelector('[data-part="return-first"]')).toBeNull()
    expect(button('Cancelar produção')!.disabled).toBe(false)
    await click('Cancelar produção')
    expect(emitted).toEqual([{ kind: 'unused', justification: 'Ajuste de quantidade no planejamento' }])
  })
})
