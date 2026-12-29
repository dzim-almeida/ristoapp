import { mount, type VueWrapper } from '@vue/test-utils'
import { afterEach, describe, expect, it } from 'vitest'
import { defineComponent, h, ref } from 'vue'

import { BaseTooltipProvider } from '@/shared/components'

import type { VendorFormRow, VendorRowErrors } from '../types'
import { newVendorRow } from '../utils'
import SupplierVendorsEditor from './SupplierVendorsEditor.vue'

let wrapper: VueWrapper | undefined
const model = ref<VendorFormRow[]>([])

function row(index: number, overrides: Partial<VendorFormRow> = {}): VendorFormRow {
  return { key: `k${index}`, id: null, name: `Vendedor ${index}`, phone: '(11) 91234-5678', is_primary: index === 0, ...overrides }
}

function mountEditor(vendors: VendorFormRow[], props: { errors?: VendorRowErrors; showErrors?: boolean } = {}) {
  model.value = vendors
  const Host = defineComponent({
    setup: () => () =>
      h(BaseTooltipProvider, () =>
        h(SupplierVendorsEditor, { vendors: model.value, 'onUpdate:vendors': (next: VendorFormRow[]) => (model.value = next), ...props }),
      ),
  })
  wrapper = mount(Host, { attachTo: document.body })
  return wrapper
}

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
  document.body.innerHTML = ''
})

const addButton = () => wrapper!.findAll('button').find((button) => button.text() === 'Adicionar vendedor')!
const lines = () => wrapper!.findAll('[data-part="vendor-line"]')
const radios = () => wrapper!.findAll('input[type="radio"]')

describe('SupplierVendorsEditor (Purchasing 02 §9.2)', () => {
  it('shows the empty text and the dashed add button without vendors', () => {
    // case 12
    mountEditor([])

    expect(wrapper!.text()).toContain('Nenhum vendedor cadastrado.')
    expect(addButton().exists()).toBe(true)
    expect(wrapper!.text()).toContain('0 de 10 vendedores')
  })

  it('makes the first vendor the primary and the second one not', async () => {
    // case 13
    mountEditor([])

    await addButton().trigger('click')
    await addButton().trigger('click')

    expect(model.value.map((vendor) => vendor.is_primary)).toEqual([true, false])
  })

  it('swaps the primary when another line is marked "Tornar principal"', async () => {
    // case 14
    mountEditor([row(0), row(1)])

    await radios()[1]!.setValue(true)

    expect(model.value.map((vendor) => vendor.is_primary)).toEqual([false, true])
    expect(lines()[0]!.text()).toContain('Tornar principal')
    expect(lines()[1]!.text()).toContain('Principal')
  })

  it('disables the trash of the primary while there are other vendors, and enables it for a single one', () => {
    // case 15
    mountEditor([row(0), row(1)])
    const trash = (index: number) => lines()[index]!.findAll('button').find((button) => button.attributes('aria-label')?.startsWith('Remover vendedor'))!
    expect(trash(0).attributes('aria-disabled')).toBe('true')
    expect(trash(1).attributes('aria-disabled')).toBeUndefined()
    wrapper!.unmount()

    mountEditor([row(0)])
    expect(trash(0).attributes('aria-disabled')).toBeUndefined()
  })

  it('keeps one primary after removing a line', async () => {
    // case 16
    mountEditor([row(0), row(1), row(2)])

    await lines()[1]!.findAll('button').find((button) => button.attributes('aria-label')?.startsWith('Remover vendedor'))!.trigger('click')

    expect(model.value).toHaveLength(2)
    expect(model.value.filter((vendor) => vendor.is_primary)).toHaveLength(1)
  })

  it('disables the add button at 10 vendors, shows the limit text and counts "10 de 10"', () => {
    // case 17
    mountEditor(Array.from({ length: 10 }, (_, index) => row(index)))

    expect(addButton().attributes('disabled')).toBeDefined()
    expect(wrapper!.text()).toContain('Limite de 10 vendedores atingido.')
    expect(wrapper!.text()).toContain('10 de 10 vendedores')
  })

  it('shows the phone error only after the blur or with showErrors, and drops the server error on edit', async () => {
    // case 18
    mountEditor([row(0, { phone: '(11) 1234' })])
    expect(wrapper!.text()).not.toContain('Telefone inválido')
    await wrapper!.get('input[aria-label="Telefone do vendedor 1"]').trigger('blur')
    expect(wrapper!.text()).toContain('Telefone inválido. Informe DDD e número.')
    wrapper!.unmount()

    mountEditor([row(0, { phone: '(11) 1234' })], { showErrors: true })
    expect(wrapper!.text()).toContain('Telefone inválido. Informe DDD e número.')
    wrapper!.unmount()

    mountEditor([row(0)], { errors: [{ name: 'Mensagem do servidor' }] })
    expect(wrapper!.text()).toContain('Mensagem do servidor')
    await wrapper!.get('input[aria-label="Nome do vendedor 1"]').setValue('Outro nome')
    expect(wrapper!.text()).not.toContain('Mensagem do servidor')
  })

  it('creates empty rows with newVendorRow', () => {
    expect(newVendorRow(true)).toMatchObject({ id: null, name: '', phone: '', is_primary: true })
  })
})
