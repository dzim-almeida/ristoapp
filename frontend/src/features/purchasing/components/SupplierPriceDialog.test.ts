import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { afterEach, describe, expect, it } from 'vitest'
import { defineComponent, h, ref } from 'vue'

import { BaseTooltipProvider } from '@/shared/components'

import type { SupplierItemRef } from '../types'
import SupplierPriceDialog from './SupplierPriceDialog.vue'

const ITEM: SupplierItemRef = {
  id: '3c2a0f5e-6f0e-4d0a-9c7e-0a1b2c3d4e5f',
  name: 'Leite integral',
  sku: 'LT-014',
  category_name: 'Laticínios',
  unit: 'l',
  base_unit: 'ml',
  is_active: true,
}

let wrapper: VueWrapper | undefined
const confirms: Array<string | null> = []

function mountDialog(props: { mode: 'link' | 'edit'; price?: string | null }) {
  confirms.length = 0
  const open = ref(true)
  wrapper = mount(
    defineComponent({
      setup: () => () =>
        h(BaseTooltipProvider, () =>
          h(SupplierPriceDialog, {
            open: open.value,
            'onUpdate:open': (value: boolean) => (open.value = value),
            mode: props.mode,
            item: ITEM,
            price: props.price ?? null,
            onConfirm: (price: string | null) => confirms.push(price),
          }),
        ),
    }),
    { attachTo: document.body },
  )
  return open
}

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
  document.body.innerHTML = ''
})

const dialogText = () => document.body.textContent ?? ''
const dialogButton = (text: string) =>
  Array.from(document.body.querySelectorAll('button')).find((b) => b.textContent?.trim() === text) as HTMLButtonElement | undefined
const priceInput = () => document.body.querySelector<HTMLInputElement>('input[name="price"]')!

async function typePrice(value: string): Promise<void> {
  const input = priceInput()
  input.focus()
  input.value = value
  input.dispatchEvent(new Event('input', { bubbles: true }))
  await flushPromises()
}

describe('SupplierPriceDialog (Purchasing 04 §9.4)', () => {
  it('in link mode shows the title and "Vincular", and confirming an empty field emits null', async () => {
    // case 33
    mountDialog({ mode: 'link' })
    await flushPromises()

    expect(dialogText()).toContain('Editar preço')
    dialogButton('Vincular')!.click()
    await flushPromises()

    expect(confirms).toEqual([null])
  })

  it('in edit mode starts from the current price, shows "Aplicar", and "Limpar preço" empties the field', async () => {
    // case 34
    mountDialog({ mode: 'edit', price: '24.5000' })
    await flushPromises()
    expect(priceInput().value).toContain('24,5')

    dialogButton('Limpar preço')!.click()
    await flushPromises()
    expect(priceInput().value).toBe('')
    dialogButton('Aplicar')!.click()
    await flushPromises()

    expect(confirms).toEqual([null])
  })

  it('refuses a zero price with a message and does not emit', async () => {
    // case 35
    mountDialog({ mode: 'edit', price: '5.0000' })
    await flushPromises()
    await typePrice('0')

    dialogButton('Aplicar')!.click()
    await flushPromises()

    expect(dialogText()).toContain('Informe um preço maior que zero.')
    expect(confirms).toEqual([])
  })

  it('emits fixed-point text with four places for "24,5", never a number', async () => {
    // case 36
    mountDialog({ mode: 'link' })
    await flushPromises()
    await typePrice('24,5')

    dialogButton('Vincular')!.click()
    await flushPromises()

    expect(confirms).toEqual(['24.5000'])
    expect(typeof confirms[0]).toBe('string')
  })

  it('does not emit on "Cancelar" and confirms with Enter', async () => {
    // case 37
    const open = mountDialog({ mode: 'link' })
    await flushPromises()
    dialogButton('Cancelar')!.click()
    await flushPromises()
    expect(confirms).toEqual([])
    expect(open.value).toBe(false)

    open.value = true
    await flushPromises()
    await typePrice('3')
    priceInput().dispatchEvent(new KeyboardEvent('keydown', { key: 'Enter', bubbles: true }))
    document.body.querySelector('form')!.dispatchEvent(new Event('submit', { bubbles: true, cancelable: true }))
    await flushPromises()
    expect(confirms).toEqual(['3.0000'])
  })

  it('names the unit of the item in the label', async () => {
    // case 38
    mountDialog({ mode: 'link' })
    await flushPromises()

    expect(dialogText()).toContain('Preço por L')
  })
})
