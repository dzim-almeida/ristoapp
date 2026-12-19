import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { afterEach, beforeAll, describe, expect, it, vi } from 'vitest'
import { defineComponent, h, reactive } from 'vue'

import { BaseTooltipProvider } from '@/shared/components'

import { BOX, itemSupplier, line, STOCK, SUPPLIER_REF } from '../purchase.fixtures'
import { purchaseService } from '../service'
import PurchaseLineRow from './PurchaseLineRow.vue'

let wrapper: VueWrapper | undefined
let props: Record<string, unknown>
let row: VueWrapper

beforeAll(() => {
  Element.prototype.scrollIntoView = () => {}
})

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
  document.body.innerHTML = ''
  vi.restoreAllMocks()
})

async function mountRow(initial: Record<string, unknown> = {}) {
  props = reactive({ line: line(), now: new Date('2026-12-18T12:00:00.000Z'), ...initial })
  const Shell = defineComponent({ setup: () => () => h(BaseTooltipProvider, () => h(PurchaseLineRow, props as never)) })
  const shell = mount(Shell, {
    attachTo: document.body,
    global: { plugins: [[VueQueryPlugin, { queryClient: new QueryClient({ defaultOptions: { queries: { retry: false } } }) }]] },
  })
  wrapper = shell
  row = shell.findComponent(PurchaseLineRow)
  await flushPromises()
}

describe('PurchaseLineRow (Purchasing 06 §9.6)', () => {
  it('summarizes name, SKU and category, stock, quantity, supplier and estimate', async () => {
    // case 44
    await mountRow()
    const text = wrapper!.text()

    expect(text).toContain('Farinha de trigo')
    expect(text).toContain('SEC-01 · Secos')
    expect(wrapper!.get('[data-part="stock"]').text()).toContain('4')
    expect(wrapper!.get('[data-part="quantity"]').text()).toContain('2 kg')
    expect(wrapper!.get('[data-part="supplier"]').text()).toBe('Alvorada')
    expect(wrapper!.get('[data-part="estimate"]').text()).toContain('65,80')
  })

  it('writes a blank quantity as a muted "0 kg" and leaves the open field empty with the placeholder "0" (Purchasing 17 D4)', async () => {
    await mountRow({ line: line({ quantity: '' }), open: true })

    const summary = wrapper!.get('[data-part="quantity"] p')
    expect(summary.text()).toBe('0 kg')
    expect(summary.classes()).toContain('text-text-muted')
    const input = wrapper!.get('input[name^="quantity-"]')
    expect((input.element as HTMLInputElement).value).toBe('')
    expect(input.attributes('placeholder')).toBe('0')
  })

  it('shows a dash and "Sem preço" when there is no reference price', async () => {
    // case 44
    await mountRow({ line: line({ referencePrice: null, referenceSource: null, supplierId: null, supplierName: null }) })

    expect(wrapper!.get('[data-part="estimate"]').text()).toContain('—')
    expect(wrapper!.get('[data-part="estimate"]').text()).toContain('Sem preço')
    expect(wrapper!.get('[data-part="supplier"]').text()).toBe('Sem fornecedor')
  })

  it('opens the stock strip with an urgent forecast in red, and has no strip without stock', async () => {
    // case 45
    vi.spyOn(purchaseService, 'listItemSuppliers').mockResolvedValue([])
    await mountRow({ open: true, line: line({ stock: { ...STOCK, coverage_days: '2.0' } }) })
    const forecast = wrapper!.get('[data-part="forecast"]')
    expect(forecast.text()).toContain('~2 dias')
    expect(forecast.classes().join(' ')).toContain('text-danger-text')

    props.line = line({ stock: null })
    await flushPromises()
    expect(wrapper!.find('[data-part="strip"]').exists()).toBe(false)
  })

  it('offers kg and g for an item based on g, plus the active packages', async () => {
    // case 46
    vi.spyOn(purchaseService, 'listItemSuppliers').mockResolvedValue([])
    await mountRow({ open: true, line: line({ packages: [BOX] }) })

    const select = wrapper!.findAllComponents({ name: 'BaseSelect' })[0]!
    const labels = (select.props('options') as { value: string; label: string }[]).map((each) => each.value)

    expect(labels).toEqual(expect.arrayContaining(['unit:kg', 'unit:g', `package:${BOX.id}`]))
    expect(labels).not.toContain('unit:un')
  })

  it('offers "Sem fornecedor" and only the active suppliers with the price, and names the main vendor', async () => {
    // case 47
    vi.spyOn(purchaseService, 'listItemSuppliers').mockResolvedValue([
      itemSupplier(),
      itemSupplier({ supplier: { id: '77777777-7777-4777-8777-777777777777', name: 'Inativo', is_active: false } }),
    ])
    await mountRow({ open: true })

    const select = wrapper!.findAllComponents({ name: 'BaseSelect' })[1]!
    const options = select.props('options') as { value: string; label: string }[]

    expect(options.map((each) => each.label)).toEqual(['Sem fornecedor', expect.stringContaining('Alvorada')])
    expect(options[1]!.label).toContain('32,90')
    expect(wrapper!.text()).toContain('Vendedor principal: José Santos')
  })

  it('puts the error border and the message under the right field', async () => {
    // case 48
    vi.spyOn(purchaseService, 'listItemSuppliers').mockResolvedValue([])
    await mountRow({ open: true, errors: { quantity: 'Informe a quantidade.' } })

    expect(wrapper!.get('li').classes().join(' ')).toContain('border-l-danger')
    expect(wrapper!.text()).toContain('Informe a quantidade.')
    expect(wrapper!.text().indexOf('Quantidade')).toBeLessThan(wrapper!.text().indexOf('Informe a quantidade.'))
  })

  it('emits remove and toggle from the labeled buttons', async () => {
    // case 49
    await mountRow()

    await wrapper!.get('button[aria-label="Remover Farinha de trigo"]').trigger('click')
    await wrapper!.get('button[aria-label="Abrir Farinha de trigo"]').trigger('click')

    expect(row.emitted('remove')).toHaveLength(1)
    expect(row.emitted('toggle')).toHaveLength(1)
    props.open = true
    await flushPromises()
    expect(wrapper!.find('button[aria-label="Fechar Farinha de trigo"]').exists()).toBe(true)
  })

  it('emits setSupplier with null when "Sem fornecedor" is chosen', async () => {
    vi.spyOn(purchaseService, 'listItemSuppliers').mockResolvedValue([itemSupplier()])
    await mountRow({ open: true })
    const select = wrapper!.findAllComponents({ name: 'BaseSelect' })[1]!

    select.vm.$emit('update:modelValue', '__none__')

    expect(row.emitted('setSupplier')?.[0]).toEqual([null])
    expect(SUPPLIER_REF.id).toBeTruthy()
  })

  it('reads the packages of a line that came from a suggestion when it opens', async () => {
    // case 19
    vi.spyOn(purchaseService, 'listItemSuppliers').mockResolvedValue([])
    const packages = vi.spyOn(purchaseService, 'getItemPackages').mockResolvedValue([BOX])
    await mountRow({ line: line({ packages: null }) })
    expect(packages).not.toHaveBeenCalled()

    props.open = true
    await flushPromises()
    expect(packages).toHaveBeenCalledOnce()
    const values = (row.findAllComponents({ name: 'BaseSelect' })[0]!.props('options') as { value: string }[]).map((each) => each.value)
    expect(values).toContain(`package:${BOX.id}`)

  })

  it('offers only the units and a hint when the packages cannot be read', async () => {
    // case 19
    vi.spyOn(purchaseService, 'listItemSuppliers').mockResolvedValue([])
    vi.spyOn(purchaseService, 'getItemPackages').mockRejectedValue(new Error('boom'))
    await mountRow({ open: true, line: line({ packages: null }) })
    const onError = (row.findAllComponents({ name: 'BaseSelect' })[0]!.props('options') as { value: string }[]).map((each) => each.value)
    expect(onError.some((value) => value.startsWith('package:'))).toBe(false)
    expect(wrapper!.text()).toContain('Não foi possível carregar as embalagens.')
  })
})
