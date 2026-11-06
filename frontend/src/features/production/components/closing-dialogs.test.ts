import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { afterEach, describe, expect, it } from 'vitest'
import { type Component, h, ref } from 'vue'

import { BaseTooltipProvider } from '@/shared/components'

import type { CloseFeedback } from '../composables/useCloseOrder'
import { orderDetail } from '../fixtures'
import CancelOrderDialog from './CancelOrderDialog.vue'
import CompleteOrderDialog from './CompleteOrderDialog.vue'

let wrapper: VueWrapper | undefined

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
  document.body.innerHTML = ''
})

const ORDER = orderDetail() // planned 15 L

async function openDialog(component: Component, feedback: CloseFeedback | null = null) {
  const open = ref(false)
  const emitted: unknown[] = []
  wrapper = mount(
    {
      render: () =>
        h(BaseTooltipProvider, () =>
          h(component, {
            open: open.value,
            order: ORDER,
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
  return { emitted, dialog: () => document.querySelector<HTMLElement>('[role="dialog"]')! }
}

const button = (label: string) =>
  [...document.querySelectorAll<HTMLButtonElement>('[role="dialog"] button')].find((node) => node.textContent?.trim() === label)

async function typeYield(value: string) {
  const input = document.querySelector<HTMLInputElement>('[role="dialog"] input[name="actualQuantity"]')!
  input.value = value
  input.dispatchEvent(new Event('input'))
  input.dispatchEvent(new Event('change'))
  await flushPromises()
}

describe('CompleteOrderDialog', () => {
  it('shows the variance of 12 of 15 L without a warning', async () => {
    // Production 06 · case 07
    const { dialog } = await openDialog(CompleteOrderDialog)
    await typeYield('12')

    expect(dialog().querySelector('[data-part="variance"]')!.textContent?.trim()).toBe('Desvio: −20,00%')
    expect(dialog().querySelector('[data-part="yield-warning"]')).toBeNull()
    expect(button('Concluir produção')).toBeDefined()
  })

  it('warns below and above 20% and asks to complete anyway', async () => {
    // Production 06 · cases 08 and 09
    const { dialog, emitted } = await openDialog(CompleteOrderDialog)
    await typeYield('11')
    expect(dialog().querySelector('[data-part="yield-warning"]')!.textContent).toContain('26,67% abaixo do previsto')
    expect(button('Concluir mesmo assim')).toBeDefined()

    await typeYield('19')
    expect(dialog().querySelector('[data-part="yield-warning"]')!.textContent).toContain('26,67% acima do previsto')
    button('Concluir mesmo assim')!.click()
    await flushPromises()
    expect(emitted).toEqual([{ actual_quantity: '19.000', portioning: { kind: 'whole' } }])
  })

  it('lists the items short of stock of a refused completion', async () => {
    // Production 06 · case 10 (the page reloads the detail: useCloseOrder)
    const { dialog } = await openDialog(CompleteOrderDialog, {
      alert: 'Saldo insuficiente para concluir a produção.',
      details: ['Tomate Italiano: necessário 45 kg, saldo 40 kg.'],
      fields: {},
      closeWith: null,
      notFound: false,
      recipeLink: false,
    })

    expect(dialog().textContent).toContain('Saldo insuficiente para concluir a produção.')
    expect(dialog().querySelector('[data-part="shortages"]')!.textContent?.trim()).toBe('Tomate Italiano: necessário 45 kg, saldo 40 kg.')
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

  it('asks the loss reason and sends it', async () => {
    // Production 06 · case 12
    const { dialog, emitted } = await openDialog(CancelOrderDialog)
    await chooseKind('Houve perda')

    expect(dialog().textContent).toContain('Motivo da perda')
    expect(button('Registrar perda')).toBeDefined()
    wrapper!.findComponent({ name: 'BaseSelect' }).vm.$emit('update:modelValue', 'burn')
    await typeJustification('Molho queimou no fundo')
    button('Registrar perda')!.click()
    await flushPromises()

    expect(emitted).toEqual([{ kind: 'loss', category: 'burn', justification: 'Molho queimou no fundo' }])
  })

  it('cancels without use, without the reason', async () => {
    // Production 06 · case 13
    const { dialog, emitted } = await openDialog(CancelOrderDialog)
    await chooseKind('Insumos não usados')
    await typeJustification('  Ajuste de quantidade no planejamento  ')

    expect(dialog().textContent).not.toContain('Motivo da perda')
    button('Cancelar produção')!.click()
    await flushPromises()

    expect(emitted).toEqual([{ kind: 'unused', justification: 'Ajuste de quantidade no planejamento' }])
  })
})
