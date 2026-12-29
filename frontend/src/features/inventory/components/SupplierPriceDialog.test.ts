import { flushPromises, mount } from '@vue/test-utils'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { h, ref } from 'vue'

import { BaseTooltipProvider } from '@/shared/components'

import type { SupplierResult } from '../composables/useItemSupplierActions'
import SupplierPriceDialog from './SupplierPriceDialog.vue'
import { itemSupplier } from './item-suppliers.fixtures'

function setup(submit: (price: string | null) => Promise<SupplierResult>, price: string | null = '24.5000') {
  const open = ref(true)
  const done = vi.fn()
  mount(
    {
      render: () =>
        h(BaseTooltipProvider, () =>
          h(SupplierPriceDialog, {
            open: open.value,
            'onUpdate:open': (value: boolean) => (open.value = value),
            row: itemSupplier({ price }),
            itemName: 'Milho em conserva',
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
const priceInput = () => dialog().querySelector<HTMLInputElement>('input[name="price"]')!
const button = (text: string) => [...dialog().querySelectorAll('button')].find((b) => b.textContent?.trim() === text)!

async function typePrice(value: string) {
  priceInput().dispatchEvent(new Event('focus'))
  priceInput().value = value
  priceInput().dispatchEvent(new Event('input', { bubbles: true }))
  await flushPromises()
}

afterEach(() => {
  document.body.innerHTML = ''
  vi.restoreAllMocks()
})

describe('SupplierPriceDialog', () => {
  it('55: opens with the current price and clears it with "Limpar preço"', async () => {
    setup(vi.fn())
    await flushPromises()
    expect(priceInput().value).toBe('24,5')
    expect(dialog().textContent).toContain('Hortifrúti São José · Milho em conserva')
    expect(dialog().textContent).toContain('Preço por kg')
    button('Limpar preço').click()
    await flushPromises()
    expect(priceInput().value).toBe('')
  })

  it('56: saving a new price sends the fixed-point text and ends', async () => {
    const submit = vi.fn().mockResolvedValue({ outcome: { notice: 'Preço atualizado.', tone: 'success' } })
    const { done, open } = setup(submit)
    await flushPromises()
    await typePrice('26,00')
    button('Salvar').click()
    await flushPromises()
    expect(submit).toHaveBeenCalledWith('26.0000')
    expect(done).toHaveBeenCalled()
    expect(open.value).toBe(false)
  })

  it('57: saving without a change only closes', async () => {
    const submit = vi.fn()
    const { open } = setup(submit)
    await flushPromises()
    button('Salvar').click()
    await flushPromises()
    expect(submit).not.toHaveBeenCalled()
    expect(open.value).toBe(false)
  })

  it('58: a price above the ceiling is refused', async () => {
    const submit = vi.fn()
    setup(submit)
    await flushPromises()
    await typePrice('100000')
    button('Salvar').click()
    await flushPromises()
    expect(dialog().textContent).toContain('O preço pode ir até R$ 99.999,9999.')
    expect(submit).not.toHaveBeenCalled()
  })
})
