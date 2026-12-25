import { flushPromises, mount } from '@vue/test-utils'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { h, ref } from 'vue'

import { BaseTooltipProvider } from '@/shared/components'

import type { CostAdjustmentResult } from '../composables/useCostAdjustment'
import type { Item } from '../types'
import CostAdjustmentDialog from './CostAdjustmentDialog.vue'

const item = (overrides: Partial<Item> = {}): Item =>
  ({
    id: '65fe7946-bb26-4a36-9c59-322acdeb072b',
    name: 'Feijão preto',
    unit: 'kg',
    kind: 'raw',
    is_active: true,
    stock: '10.000',
    average_cost: '50.0000',
    stock_value: '500.00',
    ...overrides,
  }) as Item

function setup(submit: (body: unknown) => Promise<CostAdjustmentResult>, overrides: Partial<Item> = {}) {
  const open = ref(true)
  const done = vi.fn()
  mount(
    {
      render: () =>
        h(BaseTooltipProvider, () =>
          h(CostAdjustmentDialog, {
            open: open.value,
            'onUpdate:open': (value: boolean) => (open.value = value),
            item: item(overrides),
            submit,
            onDone: done,
          }),
        ),
    },
    { attachTo: document.body },
  )
  return { open, done }
}

const dialog = () => document.querySelector('[role="dialog"]')!
const costInput = () => dialog().querySelector<HTMLInputElement>('input[name="unit_cost"]')!
const reasonInput = () => dialog().querySelector<HTMLTextAreaElement>('textarea[name="reason"]')!
const part = (name: string) => dialog().querySelector(`[data-part="${name}"]`)
const button = (text: string) => [...dialog().querySelectorAll('button')].find((b) => b.textContent?.trim() === text)!

async function typeCost(value: string) {
  costInput().dispatchEvent(new Event('focus'))
  costInput().value = value
  costInput().dispatchEvent(new Event('input', { bubbles: true }))
  await flushPromises()
}

async function typeReason(value: string) {
  reasonInput().value = value
  reasonInput().dispatchEvent(new Event('input', { bubbles: true }))
  await flushPromises()
}

afterEach(() => {
  document.body.innerHTML = ''
  vi.restoreAllMocks()
})

describe('CostAdjustmentDialog', () => {
  it('3: previews the stock value with stock, and the no-stock text without it', async () => {
    setup(vi.fn())
    await flushPromises()
    expect(dialog().textContent).toContain('Feijão preto')
    expect(part('current-cost')?.textContent).toContain('R$ 50,00 / kg')
    expect(dialog().textContent).toContain('Custo médio novo por kg')
    expect(part('preview')).toBeNull()
    await typeCost('40')
    expect(part('preview')?.textContent).toContain('Valor do estoque: R$ 500,00 → R$ 400,00')
    expect(part('note')?.textContent).toBe(
      'As saídas já lançadas não mudam. O ajuste fica no histórico de movimentações e não entra no CMV.',
    )

    document.body.innerHTML = ''
    setup(vi.fn(), { stock: '0.000', average_cost: null, stock_value: null })
    await flushPromises()
    expect(part('current-cost')?.textContent).toContain('Sem custo')
    await typeCost('40')
    expect(part('preview')?.textContent).toContain(
      'Sem saldo: o custo novo vale para as fichas técnicas e a próxima entrada pondera a partir dele.',
    )
  })

  it('4: a valid adjustment sends the body and closes', async () => {
    const submit = vi.fn().mockResolvedValue({ outcome: { notice: 'Custo médio ajustado para R$ 40,00 / kg.', tone: 'success' } })
    const { open, done } = setup(submit)
    await flushPromises()
    await typeCost('40')
    await typeReason('  Erro na nota  ')
    button('Ajustar custo').click()
    await flushPromises()
    expect(submit).toHaveBeenCalledWith({ unit_cost: '40.0000', unit: 'kg', reason: 'Erro na nota' })
    expect(done).toHaveBeenCalledWith({ notice: 'Custo médio ajustado para R$ 40,00 / kg.', tone: 'success' })
    expect(open.value).toBe(false)
  })

  it('an item kept in g starts per kg: the preview converts and the unit goes in the body', async () => {
    const submit = vi.fn().mockResolvedValue({ outcome: null })
    setup(submit, { unit: 'g', stock: '10000.000', average_cost: '0.0500' })
    await flushPromises()
    expect(dialog().textContent).toContain('Unidade de referência')
    expect(dialog().querySelector('[role="combobox"]')?.textContent).toContain('Quilograma (kg)')
    expect(part('current-cost')?.textContent).toContain('R$ 50,00 / kg')
    await typeCost('10,85')
    expect(part('preview')?.textContent).toContain('R$ 500,00 → R$ 108,50')
    await typeReason('Erro na nota')
    button('Ajustar custo').click()
    await flushPromises()
    expect(submit).toHaveBeenCalledWith({ unit_cost: '10.8500', unit: 'kg', reason: 'Erro na nota' })
  })

  it('changing the reference unit keeps the typed cost and changes what it is per', async () => {
    const submit = vi.fn().mockResolvedValue({ outcome: null })
    setup(submit)
    await flushPromises()
    await typeCost('0,04')
    const trigger = dialog().querySelector<HTMLElement>('[role="combobox"]')!
    trigger.dispatchEvent(new KeyboardEvent('keydown', { key: 'Enter', bubbles: true }))
    await flushPromises()
    const grams = [...document.querySelectorAll<HTMLElement>('[role="option"]')].find((o) => o.textContent?.includes('Grama (g)'))!
    grams.dispatchEvent(new KeyboardEvent('keydown', { key: 'Enter', bubbles: true }))
    await flushPromises()
    expect(dialog().textContent).toContain('Custo médio novo por g')
    expect(part('current-cost')?.textContent).toContain('R$ 0,05 / g')
    expect(part('preview')?.textContent).toContain('R$ 500,00 → R$ 400,00')
    await typeReason('Erro na nota')
    button('Ajustar custo').click()
    await flushPromises()
    expect(submit).toHaveBeenCalledWith({ unit_cost: '0.0400', unit: 'g', reason: 'Erro na nota' })
  })

  it('local errors stay in the fields, without calling the API', async () => {
    const submit = vi.fn()
    setup(submit)
    await flushPromises()
    button('Ajustar custo').click()
    await flushPromises()
    expect(dialog().textContent).toContain('Informe um custo maior que zero.')
    expect(dialog().textContent).toContain('Informe o motivo (de 3 a 200 caracteres).')
    expect(submit).not.toHaveBeenCalled()
  })

  it('5: a validation error of the API goes under the field and the dialog stays open', async () => {
    const submit = vi.fn().mockResolvedValue({ fields: { reason: 'Motivo inválido.' } })
    const { open } = setup(submit)
    await flushPromises()
    await typeCost('40')
    await typeReason('Erro na nota')
    button('Ajustar custo').click()
    await flushPromises()
    expect(dialog().textContent).toContain('Motivo inválido.')
    expect(open.value).toBe(true)
  })

  it('a general error shows an alert and the dialog stays open', async () => {
    const submit = vi.fn().mockResolvedValue({ error: 'Não foi possível ajustar o custo. Tente novamente.' })
    const { open } = setup(submit)
    await flushPromises()
    await typeCost('40')
    await typeReason('Erro na nota')
    button('Ajustar custo').click()
    await flushPromises()
    expect(dialog().querySelector('[role="alert"], [aria-live]')?.textContent).toContain('Não foi possível ajustar o custo.')
    expect(open.value).toBe(true)
  })

  it('6: the same cost closes without calling the API', async () => {
    const submit = vi.fn()
    const { open, done } = setup(submit)
    await flushPromises()
    await typeCost('50')
    await typeReason('Erro na nota')
    button('Ajustar custo').click()
    await flushPromises()
    expect(submit).not.toHaveBeenCalled()
    expect(done).toHaveBeenCalledWith({ notice: 'O custo médio já era esse.', tone: 'success' })
    expect(open.value).toBe(false)
  })
})
