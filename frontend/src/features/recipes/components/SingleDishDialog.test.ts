import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { enableAutoUnmount, flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { h, ref } from 'vue'

import { ApiError } from '@/shared/api/errors'
import { BaseTooltipProvider } from '@/shared/components'

import { recipesService } from '../service'
import type { Recipe, SingleDishMode, SingleDishPreview } from '../types'
import SingleDishDialog from './SingleDishDialog.vue'

const RECIPE_ID = '11111111-1111-4111-8111-111111111111'

const recipe = (otherFees = '0.00') =>
  ({ id: RECIPE_ID, recipe_type: 'final_dish', portions: 4, financials: { other_fees: otherFees } }) as Recipe

const PREVIEW: SingleDishPreview = {
  portions: 4,
  items: [
    { name: 'Carne seca', unit_before: 'g', gross_before: '800.000', unit_after: 'g', gross_after: '200.000' },
    { name: 'Mandioca', unit_before: 'kg', gross_before: '1.200', unit_after: 'g', gross_after: '300.000' },
  ],
  before: { labor_cost: '12.00', additional_costs: '0.00', other_fees: '0.00', cost_per_dish: '14.20' },
  after: { labor_cost: '3.00', additional_costs: '0.00', other_fees: '0.00', cost_per_dish: '14.20' },
}
const withFees = (merged: boolean): SingleDishPreview => ({
  ...PREVIEW,
  before: { ...PREVIEW.before, other_fees: '3.00' },
  after: { ...PREVIEW.after, additional_costs: merged ? '0.75' : '0.00', other_fees: merged ? '0.00' : '0.75' },
})

let wrapper: VueWrapper

enableAutoUnmount(afterEach)

async function open(mode: SingleDishMode = 'divide', current: Recipe = recipe()) {
  const isOpen = ref(true)
  const root = mount(
    {
      render: () =>
        h(BaseTooltipProvider, () =>
          h(SingleDishDialog, { open: isOpen.value, recipe: current, mode, 'onUpdate:open': (value: boolean) => (isOpen.value = value) }),
        ),
    },
    { attachTo: document.body, global: { plugins: [[VueQueryPlugin, { queryClient: new QueryClient() }]] } },
  )
  wrapper = root.findComponent(SingleDishDialog)
  await flushPromises()
}

const dialog = () => document.querySelector<HTMLElement>('[role="dialog"]')!
const text = () => dialog().textContent!.replace(/\s+/g, ' ')
const rows = () =>
  [...dialog().querySelectorAll('tbody tr')].map((row) => [...row.children].map((cell) => cell.textContent!.trim()))
const button = (label: string) =>
  [...dialog().querySelectorAll('button')].find((candidate) => candidate.textContent!.trim() === label)!
const checkbox = () => dialog().querySelector<HTMLInputElement>('input[type="checkbox"]')
async function press(label: string) {
  button(label).click()
  await flushPromises()
}

const preview = vi.spyOn(recipesService, 'previewSingleDish')
const apply = vi.spyOn(recipesService, 'applySingleDish')

beforeEach(() => {
  preview.mockReset().mockResolvedValue(PREVIEW)
  apply.mockReset().mockResolvedValue({ ...recipe(), portions: 1 })
})

describe('SingleDishDialog', () => {
  it('shows the lines and the cost before and after dividing', async () => {
    // case 6
    await open()

    expect(preview).toHaveBeenCalledExactlyOnceWith(RECIPE_ID, { mode: 'divide', portions: 4, merge_other_fees: false })
    expect(text()).toContain('Dividir a ficha por 4?')
    expect(text()).toContain('A ficha passa a ser de 1 prato. O custo e o preço de cada prato não mudam.')
    expect(rows()).toEqual([
      ['Carne seca', '800 g', '200 g'],
      ['Mandioca', '1,200 kg', '300 g'],
      ['Mão de obra', 'R$ 12,00', 'R$ 3,00'],
      ['Custo de 1 prato', 'R$ 14,20', 'R$ 14,20'],
    ])
    expect(text()).toContain('O consumo esperado das vendas já lançadas não é recalculado.')
    expect(button('Dividir por 4').disabled).toBe(false)
  })

  it('marks a cost that is lower than the real one (review R1)', async () => {
    await open('keep', { ...recipe(), missing_cost: true })
    const [cost] = [...dialog().querySelectorAll('tbody tr')]
    expect(cost!.textContent).toContain('Custo de 1 prato')
    expect(cost!.textContent).toContain('Algum insumo está sem custo: o valor real é maior.')
  })

  it('shows only the cost of one dish when the quantities already are of one', async () => {
    // case 7
    preview.mockResolvedValue({ ...PREVIEW, after: { ...PREVIEW.before, cost_per_dish: '56.80' } })
    await open('keep')

    expect(preview).toHaveBeenCalledWith(RECIPE_ID, { mode: 'keep', portions: 4, merge_other_fees: false })
    expect(text()).toContain('As quantidades já são de 1 prato?')
    expect(text()).toContain(
      'A ficha passa a ser de 1 prato, com as mesmas quantidades. O custo de cada prato deixa de ser dividido por 4.',
    )
    expect(rows()).toEqual([['Custo de 1 prato', 'R$ 14,20', 'R$ 56,80']])

    await press('Confirmar')
    expect(apply).toHaveBeenCalledWith(RECIPE_ID, { mode: 'keep', portions: 4, merge_other_fees: false })
    expect(wrapper.emitted('applied')).toHaveLength(1)
    expect(wrapper.emitted('update:open')).toEqual([[false]])
  })

  it('offers to add the other fees, and asks the preview again when the box changes', async () => {
    // case 8
    preview.mockImplementation(async (_id, body) => withFees(body.merge_other_fees))
    await open('divide', recipe('3.00'))

    expect(checkbox()!.checked).toBe(true)
    expect(text()).toContain('Somar “Outros valores” (R$ 3,00) aos gastos adicionais. O custo total continua o mesmo.')
    expect(rows()[3]).toEqual(['Gastos adicionais', 'R$ 0,00', 'R$ 0,75'])

    checkbox()!.click()
    await flushPromises()
    expect(preview).toHaveBeenLastCalledWith(RECIPE_ID, { mode: 'divide', portions: 4, merge_other_fees: false })
    expect(rows().map((row) => row[0])).not.toContain('Gastos adicionais')

    await press('Dividir por 4')
    expect(apply).toHaveBeenCalledWith(RECIPE_ID, { mode: 'divide', portions: 4, merge_other_fees: false })
  })

  it('marks no cost when every ingredient has one', async () => {
    await open()
    expect(dialog().querySelector('[data-part="missing-cost"]')).toBeNull()
  })

  it('has no box without other fees', async () => {
    // case 8
    await open()
    expect(checkbox()).toBeNull()
  })

  it('keeps the answer of the last choice when an older one arrives later', async () => {
    let answerFirst: (value: SingleDishPreview) => void = () => undefined
    preview.mockImplementationOnce(() => new Promise((resolve) => (answerFirst = resolve)))
    preview.mockResolvedValueOnce(withFees(false))
    await open('divide', recipe('3.00'))
    expect(button('Dividir por 4').disabled).toBe(true)

    checkbox()!.click()
    await flushPromises()
    answerFirst(withFees(true))
    await flushPromises()
    expect(rows().map((row) => row[0])).not.toContain('Gastos adicionais')
  })

  it('says when the cost changes by rounding only', async () => {
    // case 9
    preview.mockResolvedValue({ ...PREVIEW, after: { ...PREVIEW.after, cost_per_dish: '14.21' } })
    await open()
    expect(text()).toContain('A ficha passa a ser de 1 prato. O preço não muda, e o custo muda só por arredondamento.')
  })

  it('locks the button while the preview loads', async () => {
    preview.mockReturnValue(new Promise(() => undefined))
    await open()
    expect(dialog().querySelector('[aria-busy="true"]')).not.toBeNull()
    expect(button('Dividir por 4').disabled).toBe(true)
  })

  it('closes and hands over a recipe changed by someone else', async () => {
    // case 10
    apply.mockRejectedValue(new ApiError(409, 'RECIPE_PORTIONS_CHANGED', 'Esta ficha mudou. Abra de novo para ver como está.'))
    await open()
    await press('Dividir por 4')
    expect(wrapper.emitted('changed')).toEqual([['Esta ficha mudou. Abra de novo para ver como está.']])
    expect(wrapper.emitted('update:open')).toEqual([[false]])
  })

  it('locks the button when a quantity would vanish', async () => {
    // case 10
    const message = 'A quantidade de Sal fica zerada depois de dividir. Ajuste a ficha antes.'
    preview.mockRejectedValue(new ApiError(422, 'SINGLE_DISH_QUANTITY_ZERO', message))
    await open()
    expect(dialog().querySelector('[role="alert"]')!.textContent).toContain(message)
    expect(button('Dividir por 4').disabled).toBe(true)
    expect(button('Tentar de novo')).toBeUndefined()
  })

  it('hands over a recipe that is gone', async () => {
    // case 10
    preview.mockRejectedValue(new ApiError(404, 'RECIPE_NOT_FOUND', 'Ficha técnica não encontrada.'))
    await open()
    expect(wrapper.emitted('gone')).toHaveLength(1)
    expect(wrapper.emitted('update:open')).toEqual([[false]])
  })

  it('can try again after a network failure, in the preview and in the application', async () => {
    // case 10
    const failure = new ApiError(0, 'NETWORK_ERROR', 'Sem conexão.')
    preview.mockRejectedValueOnce(failure)
    await open()
    expect(dialog().querySelector('[role="alert"]')!.textContent).toContain('Sem conexão.')
    expect(button('Dividir por 4').disabled).toBe(true)

    await press('Tentar de novo')
    expect(dialog().querySelector('[role="alert"]')).toBeNull()
    expect(rows()).toHaveLength(4)

    apply.mockRejectedValueOnce(failure)
    await press('Dividir por 4')
    expect(dialog().querySelector('[role="alert"]')!.textContent).toContain('Sem conexão.')
    expect(button('Dividir por 4').disabled).toBe(false)
    expect(wrapper.emitted('update:open')).toBeUndefined()

    await press('Dividir por 4')
    expect(wrapper.emitted('applied')).toHaveLength(1)
  })

  it('cancels without applying', async () => {
    // case 11
    await open()
    await press('Cancelar')
    expect(apply).not.toHaveBeenCalled()
    expect(wrapper.emitted('update:open')).toEqual([[false]])
  })

  it('does not close while it applies', async () => {
    // case 11
    apply.mockReturnValue(new Promise(() => undefined))
    await open()
    await press('Dividir por 4')

    expect(button('Cancelar').disabled).toBe(true)
    dialog().dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape', bubbles: true, cancelable: true }))
    await flushPromises()
    expect(wrapper.emitted('update:open')).toBeUndefined()
    // The loading button also reads its state to screen readers
    const applying = [...dialog().querySelectorAll('button')].find((node) => node.textContent!.includes('Dividir por 4'))!
    expect(applying.disabled).toBe(true)
  })
})
