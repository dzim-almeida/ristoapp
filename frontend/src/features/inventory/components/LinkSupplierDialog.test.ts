import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount } from '@vue/test-utils'
import { afterEach, beforeAll, describe, expect, it, vi } from 'vitest'
import { h, nextTick, ref } from 'vue'

import { BaseTooltipProvider } from '@/shared/components'

import type { SupplierResult } from '../composables/useItemSupplierActions'
import { SUPPLIER_SEARCH_DEBOUNCE_MS } from '../constants'
import { inventoryService } from '../service'
import type { SupplierOption } from '../types'
import LinkSupplierDialog from './LinkSupplierDialog.vue'
import { SUPPLIER_A, SUPPLIER_B, supplierItem } from './item-suppliers.fixtures'

const OPTIONS: SupplierOption[] = [
  { id: SUPPLIER_A, name: 'Hortifrúti São José', is_active: true, primary_vendor: { name: 'Rafael Souza' } },
  { id: SUPPLIER_B, name: 'Hortaliças Boa Vista', is_active: true, primary_vendor: null },
]

function setup(submit: (supplierId: string, price: string | null) => Promise<SupplierResult>, linkedIds: string[] = []) {
  const queryClient = new QueryClient({ defaultOptions: { queries: { retry: false } } })
  const open = ref(true)
  const done = vi.fn()
  const wrapper = mount(
    {
      render: () =>
        h(BaseTooltipProvider, () =>
          h(LinkSupplierDialog, {
            open: open.value,
            'onUpdate:open': (value: boolean) => (open.value = value),
            item: supplierItem(),
            linkedIds,
            submit,
            onDone: done,
          }),
        ),
    },
    { attachTo: document.body, global: { plugins: [[VueQueryPlugin, { queryClient }]] } },
  )
  return { wrapper, open, done }
}

const dialog = () => document.querySelector('[role="dialog"]')!
const dialogText = () => dialog().textContent ?? ''
const comboInput = () => dialog().querySelector<HTMLInputElement>('input[role="combobox"]')!
const options = () => [...document.querySelectorAll('[role="option"]')]
const button = (text: string) => [...dialog().querySelectorAll('button')].find((b) => b.textContent?.trim() === text)!
const wait = (ms: number) => new Promise((resolve) => setTimeout(resolve, ms))

async function search(term: string) {
  comboInput().focus()
  comboInput().value = term
  comboInput().dispatchEvent(new Event('input'))
  await nextTick()
  await wait(SUPPLIER_SEARCH_DEBOUNCE_MS + 50)
  await flushPromises()
}

async function choose(label: string) {
  const option = options().find((item) => item.textContent?.includes(label))!
  option.dispatchEvent(new PointerEvent('pointerdown', { bubbles: true, pointerType: 'mouse' }))
  ;(option as HTMLElement).click()
  await flushPromises()
}

async function typePrice(value: string) {
  const input = dialog().querySelector<HTMLInputElement>('input[name="price"]')!
  input.dispatchEvent(new Event('focus'))
  input.value = value
  input.dispatchEvent(new Event('input', { bubbles: true }))
  await flushPromises()
}

async function submitForm() {
  dialog().querySelector<HTMLFormElement>('form')!.dispatchEvent(new Event('submit', { cancelable: true }))
  await flushPromises()
}

beforeAll(() => {
  Element.prototype.scrollIntoView = () => {}
})

afterEach(() => {
  document.body.innerHTML = ''
  vi.restoreAllMocks()
})

describe('LinkSupplierDialog', () => {
  it('47: opens empty, even when opened again', async () => {
    const { open } = setup(async () => ({ outcome: null }))
    await flushPromises()
    expect(comboInput().value).toBe('')
    await search('hort')
    open.value = false
    await flushPromises()
    open.value = true
    await flushPromises()
    expect(comboInput().value).toBe('')
  })

  it('48: under 2 letters asks for more and does not search', async () => {
    const searchSuppliers = vi.spyOn(inventoryService, 'searchSuppliers').mockResolvedValue([])
    setup(async () => ({ outcome: null }))
    await flushPromises()
    await search('h')
    comboInput().click()
    await flushPromises()
    expect(document.body.textContent).toContain('Digite ao menos 2 letras.')
    expect(searchSuppliers).not.toHaveBeenCalled()
  })

  it('49: searches and shows the name and the vendor', async () => {
    const searchSuppliers = vi.spyOn(inventoryService, 'searchSuppliers').mockResolvedValue(OPTIONS)
    setup(async () => ({ outcome: null }))
    await flushPromises()
    await search('hort')
    expect(searchSuppliers).toHaveBeenCalledWith('hort')
    expect(options().map((item) => item.textContent)).toEqual([expect.stringContaining('Hortifrúti São José'), expect.stringContaining('Hortaliças Boa Vista')])
    expect(options()[0]!.textContent).toContain('Rafael Souza')
  })

  it('50: a supplier already linked is off, with "Já vinculado"', async () => {
    vi.spyOn(inventoryService, 'searchSuppliers').mockResolvedValue(OPTIONS)
    const submit = vi.fn()
    setup(submit, [SUPPLIER_A])
    await flushPromises()
    await search('hort')
    const linked = options().find((item) => item.textContent?.includes('Hortifrúti São José'))!
    expect(linked.textContent).toContain('Já vinculado')
    expect(linked.getAttribute('aria-disabled') === 'true' || linked.hasAttribute('data-disabled')).toBe(true)
  })

  it('51: without a supplier, asks to choose and sends nothing', async () => {
    const submit = vi.fn()
    setup(submit)
    await flushPromises()
    await submitForm()
    expect(dialogText()).toContain('Escolha o fornecedor.')
    expect(submit).not.toHaveBeenCalled()
  })

  it('52: links the chosen supplier without a price', async () => {
    vi.spyOn(inventoryService, 'searchSuppliers').mockResolvedValue(OPTIONS)
    const submit = vi.fn().mockResolvedValue({ outcome: { notice: 'Fornecedor vinculado.', tone: 'success' } })
    const { done, open } = setup(submit)
    await flushPromises()
    await search('hort')
    await choose('Hortifrúti São José')
    await submitForm()
    expect(submit).toHaveBeenCalledWith(SUPPLIER_A, null)
    expect(done).toHaveBeenCalledWith({ outcome: { notice: 'Fornecedor vinculado.', tone: 'success' } })
    expect(open.value).toBe(false)
  })

  it('53: a price of zero is refused before sending', async () => {
    vi.spyOn(inventoryService, 'searchSuppliers').mockResolvedValue(OPTIONS)
    const submit = vi.fn()
    setup(submit)
    await flushPromises()
    await search('hort')
    await choose('Hortifrúti São José')
    await typePrice('0')
    await submitForm()
    expect(dialogText()).toContain('Informe um preço maior que zero.')
    expect(submit).not.toHaveBeenCalled()
  })

  it('54: an inactive supplier keeps the dialog open with the message and drops the choice', async () => {
    vi.spyOn(inventoryService, 'searchSuppliers').mockResolvedValue(OPTIONS)
    const submit = vi.fn().mockResolvedValue({ error: 'Este fornecedor está inativo. Reative-o antes de continuar.', dropSupplier: true })
    const { open } = setup(submit)
    await flushPromises()
    await search('hort')
    await choose('Hortifrúti São José')
    await submitForm()
    expect(dialogText()).toContain('Este fornecedor está inativo. Reative-o antes de continuar.')
    expect(open.value).toBe(true)
    expect(comboInput().value).toBe('')
    expect(button('Vincular')).toBeTruthy()
  })
})
