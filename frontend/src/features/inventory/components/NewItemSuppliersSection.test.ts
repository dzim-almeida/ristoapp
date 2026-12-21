import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { afterEach, beforeAll, describe, expect, it, vi } from 'vitest'
import { h, nextTick } from 'vue'

import { BaseDecimalInput, BaseTooltipProvider } from '@/shared/components'

import { SUPPLIER_SEARCH_DEBOUNCE_MS } from '../constants'
import { inventoryService } from '../service'
import type { NewItemSupplier, SupplierOption, Unit } from '../types'
import NewItemSuppliersSection from './NewItemSuppliersSection.vue'

const A = '6f1c0b52-1c2d-4e3f-8a4b-5c6d7e8f9a0b'
const B = '7a2d1c63-2d3e-4f40-9b5c-6d7e8f9a0b1c'
const ROWS: NewItemSupplier[] = [
  { supplierId: A, name: 'Hortifrúti São José', vendorName: 'Rafael Souza', price: '24.5000' },
  { supplierId: B, name: 'Laticínios Boa Vista', vendorName: null, price: null },
]
const OPTIONS: SupplierOption[] = [
  { id: A, name: 'Hortifrúti São José', is_active: true, primary_vendor: { name: 'Rafael Souza' } },
  { id: B, name: 'Laticínios Boa Vista', is_active: true, primary_vendor: null },
]

interface Props {
  rows?: NewItemSupplier[]
  unit?: Unit | null
  errors?: Record<string, string>
  atLimit?: boolean
  unitChanged?: boolean
}

let wrapper: VueWrapper | undefined
let events: Record<string, unknown[][]> = {}

function mountSection(props: Props = {}) {
  events = { add: [], remove: [], price: [], edited: [] }
  wrapper = mount(
    {
      render: () =>
        h(BaseTooltipProvider, () =>
          h(NewItemSuppliersSection, {
            rows: props.rows ?? [],
            unit: props.unit === undefined ? 'kg' : props.unit,
            errors: props.errors ?? {},
            atLimit: props.atLimit ?? false,
            unitChanged: props.unitChanged ?? false,
            onAdd: (...args: unknown[]) => events.add!.push(args),
            onRemove: (...args: unknown[]) => events.remove!.push(args),
            onPrice: (...args: unknown[]) => events.price!.push(args),
            onEdited: (...args: unknown[]) => events.edited!.push(args),
          }),
        ),
    },
    { attachTo: document.body, global: { plugins: [[VueQueryPlugin, { queryClient: new QueryClient({ defaultOptions: { queries: { retry: false } } }) }]] } },
  )
  return wrapper
}

const wait = (ms: number) => new Promise((resolve) => setTimeout(resolve, ms))
const comboInput = () => document.querySelector<HTMLInputElement>('input[role="combobox"]')!
const options = () => [...document.querySelectorAll('[role="option"]')]

async function search(term: string) {
  comboInput().focus()
  comboInput().value = term
  comboInput().dispatchEvent(new Event('input'))
  await nextTick()
  await wait(SUPPLIER_SEARCH_DEBOUNCE_MS + 50)
  await flushPromises()
}

beforeAll(() => {
  Element.prototype.scrollIntoView = () => {}
})

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
  document.body.innerHTML = ''
  vi.restoreAllMocks()
})

describe('NewItemSuppliersSection', () => {
  it('20: empty, with the counter', () => {
    mountSection()
    expect(wrapper!.get('[data-part="suppliers-empty"]').text()).toBe('Nenhum fornecedor escolhido.')
    expect(wrapper!.get('[data-part="suppliers-count"]').text()).toBe('0 de 20 fornecedores')
  })

  it('21: lists the chosen suppliers with vendor, price field and bin', () => {
    mountSection({ rows: ROWS })
    const lines = wrapper!.findAll('[data-part="new-supplier-line"]')
    expect(lines).toHaveLength(2)
    expect(lines[0]!.text()).toContain('Hortifrúti São José')
    expect(lines[0]!.text()).toContain('Vendedor: Rafael Souza')
    expect(lines[1]!.text()).not.toContain('Vendedor')
    expect(wrapper!.findAllComponents(BaseDecimalInput)).toHaveLength(2)
    expect(wrapper!.get('[data-part="suppliers-count"]').text()).toBe('2 de 20 fornecedores')
  })

  it('22: under 2 letters asks for more and does not search', async () => {
    const searchSuppliers = vi.spyOn(inventoryService, 'searchSuppliers').mockResolvedValue([])
    mountSection()
    await search('h')
    comboInput().click()
    await flushPromises()
    expect(document.body.textContent).toContain('Digite ao menos 2 letras.')
    expect(searchSuppliers).not.toHaveBeenCalled()
  })

  it('23: shows the name and the vendor of the results', async () => {
    vi.spyOn(inventoryService, 'searchSuppliers').mockResolvedValue(OPTIONS)
    mountSection()
    await search('hort')
    expect(options()).toHaveLength(2)
    expect(options()[0]!.textContent).toContain('Rafael Souza')
  })

  it('24: a supplier already chosen is off, with "Já adicionado"', async () => {
    vi.spyOn(inventoryService, 'searchSuppliers').mockResolvedValue(OPTIONS)
    mountSection({ rows: [ROWS[0]!] })
    await search('hort')
    const added = options().find((item) => item.textContent?.includes('Hortifrúti São José'))!
    expect(added.textContent).toContain('Já adicionado')
    expect(added.getAttribute('aria-disabled') === 'true' || added.hasAttribute('data-disabled')).toBe(true)
  })

  it('25: choosing a result emits add and clears the search', async () => {
    vi.spyOn(inventoryService, 'searchSuppliers').mockResolvedValue(OPTIONS)
    mountSection()
    await search('lat')
    const option = options().find((item) => item.textContent?.includes('Laticínios Boa Vista'))!
    option.dispatchEvent(new PointerEvent('pointerdown', { bubbles: true, pointerType: 'mouse' }))
    ;(option as HTMLElement).click()
    await flushPromises()
    expect(events.add).toEqual([[OPTIONS[1]]])
    expect(comboInput().value).toBe('')
  })

  it('26: typing a price emits it as fixed-point text', async () => {
    mountSection({ rows: ROWS })
    wrapper!.findAllComponents(BaseDecimalInput)[1]!.vm.$emit('update:modelValue', '12.5000')
    await flushPromises()
    expect(events.price).toEqual([[B, '12.5000']])
  })

  it('27: the bin emits remove and names the supplier', async () => {
    mountSection({ rows: ROWS })
    const bin = wrapper!.get('[aria-label="Remover Hortifrúti São José"]')
    await bin.trigger('click')
    expect(events.remove).toEqual([[A]])
  })

  it('28: without a unit the price is off, with the hint', () => {
    mountSection({ rows: ROWS, unit: null })
    expect(wrapper!.text()).toContain('Preço por unidade do insumo')
    expect(wrapper!.text()).toContain('Escolha a unidade do insumo para informar o preço.')
    expect(wrapper!.get('input[name="suppliers[0].price"]').attributes('disabled')).toBeDefined()
  })

  it('29: with the unit the label names it', () => {
    mountSection({ rows: ROWS, unit: 'kg' })
    expect(wrapper!.text()).toContain('Preço por kg')
    expect(wrapper!.get('input[name="suppliers[0].price"]').attributes('disabled')).toBeUndefined()
  })

  it('30: shows the errors of the server under the name and under the price', () => {
    mountSection({
      rows: ROWS,
      errors: { 'suppliers[0].supplierId': 'Este fornecedor está inativo. Reative-o antes de continuar.', 'suppliers[1].price': 'Informe um preço maior que zero.' },
    })
    const alerts = wrapper!.findAll('[role="alert"]').map((node) => node.text())
    expect(alerts).toContain('Este fornecedor está inativo. Reative-o antes de continuar.')
    expect(wrapper!.text()).toContain('Informe um preço maior que zero.')
  })

  it('31: tells that the unit changed', () => {
    mountSection({ rows: ROWS, unitChanged: true })
    expect(wrapper!.get('[data-part="unit-changed"]').text()).toBe('A unidade mudou: informe os preços de novo.')
    expect(wrapper!.get('[data-part="unit-changed"]').attributes('role')).toBe('status')
  })

  it('32: at the limit the search is off, with the hint', () => {
    mountSection({ rows: ROWS, atLimit: true })
    expect(wrapper!.get('[data-part="suppliers-limit"]').text()).toBe('Limite de 20 fornecedores por insumo atingido.')
    expect(comboInput().disabled).toBe(true)
  })
})
