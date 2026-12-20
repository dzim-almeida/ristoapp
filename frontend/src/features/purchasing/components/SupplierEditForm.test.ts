import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { defineComponent, h } from 'vue'

import { BaseTooltipProvider } from '@/shared/components'

import { chooseSituation } from '../select-situation.test-helper'
import { supplierService } from '../service'
import type { SaveFeedback, Supplier } from '../types'
import SupplierEditForm from './SupplierEditForm.vue'
import ItemSearchField from './ItemSearchField.vue'

const SUPPLIER: Supplier = {
  id: '8b0e0f5e-6f0e-4d0a-9c7e-0a1b2c3d4e5f',
  name: 'Distribuidora Alvorada',
  description: 'Entregas às terças',
  is_active: true,
  vendors: [
    { id: '9c1f1a6f-7a1f-4e1b-8d8f-1b2c3d4e5f60', name: 'Mariana Souza', phone: '11987654321', is_primary: true },
    { id: '9c1f1a6f-7a1f-4e1b-8d8f-1b2c3d4e5f61', name: 'Renata Faria', phone: '11974560011', is_primary: false },
  ],
  item_count: 4,
  created_at: '2026-09-03T10:00:00.000Z',
  updated_at: '2026-12-15T14:03:11.204Z',
}

let wrapper: VueWrapper | undefined

function mountForm(props: { feedback?: SaveFeedback; supplier?: Supplier } = {}) {
  const Host = defineComponent({
    setup: () => () => h(BaseTooltipProvider, () => h(SupplierEditForm, { supplier: props.supplier ?? SUPPLIER, feedback: props.feedback ?? null })),
  })
  wrapper = mount(Host, {
    attachTo: document.body,
    global: { plugins: [[VueQueryPlugin, { queryClient: new QueryClient({ defaultOptions: { queries: { retry: false } } }) }]] },
  })
  return wrapper
}

beforeEach(() => {
  vi.spyOn(supplierService, 'listSupplierItems').mockResolvedValue({
    data: [],
    meta: { page: 1, page_size: 10, total_items: 0, total_pages: 0 },
  })
})

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
  document.body.innerHTML = ''
  vi.restoreAllMocks()
})

const form = () => wrapper!.findComponent(SupplierEditForm)
const nameInput = () => wrapper!.get('input[name="name"]')
const feedback = (overrides: Partial<SaveFeedback>): SaveFeedback => ({ alert: null, fields: {}, stale: false, notFound: false, focus: null, itemErrors: {}, ...overrides })

describe('SupplierEditForm (Purchasing 03 §9.1)', () => {
  it('shows the name, the description, the situation and the vendors of the supplier', async () => {
    // case 21
    mountForm()
    await flushPromises()

    expect((nameInput().element as HTMLInputElement).value).toBe('Distribuidora Alvorada')
    expect((wrapper!.get('textarea[name="description"]').element as HTMLTextAreaElement).value).toBe('Entregas às terças')
    expect(wrapper!.text()).toContain('Situação')
    // The situation is a select (not a segmented control) showing the saved one
    expect(wrapper!.find('[role="radio"]').exists()).toBe(false)
    expect(wrapper!.get('[role="combobox"]').text()).toBe('Ativo')
    expect((wrapper!.get('input[aria-label="Nome do vendedor 2"]').element as HTMLInputElement).value).toBe('Renata Faria')
    expect((wrapper!.get('input[aria-label="Telefone do vendedor 1"]').element as HTMLInputElement).value).toBe('(11) 98765-4321')
    expect(wrapper!.text()).toContain('Nenhuma alteração para salvar')
  })

  it('turns the bar on when the name is edited and off when it goes back to the original', async () => {
    // case 22
    mountForm()

    await nameInput().setValue('Alvorada Nova')
    expect(wrapper!.text()).toContain('1 alteração pendente')
    expect(form().emitted('dirtyChange')!.at(-1)).toEqual([true])

    await nameInput().setValue('Distribuidora Alvorada')
    expect(wrapper!.text()).toContain('Nenhuma alteração para salvar')
    expect(form().emitted('dirtyChange')!.at(-1)).toEqual([false])
  })

  it('shows the hint of the situation and counts the change when "Inativo" is marked', async () => {
    // case 23
    mountForm()
    expect(wrapper!.text()).toContain('Fornecedor inativo não aparece em novos vínculos nem em novas entradas. O histórico continua.')

    await chooseSituation('Inativo')

    expect(wrapper!.text()).toContain('1 alteração pendente')
  })

  it('shows the reload button when the snapshot is stale and emits reload', async () => {
    // case 24
    mountForm({ feedback: feedback({ stale: true, alert: 'Este fornecedor foi alterado por outra pessoa.' }) })

    const reload = wrapper!.findAll('button').find((button) => button.text() === 'Recarregar e descartar minhas alterações')!
    await reload.trigger('click')

    expect(wrapper!.text()).toContain('Este fornecedor foi alterado por outra pessoa.')
    expect(form().emitted('reload')).toHaveLength(1)
  })

  it('marks the vendor line of a server error', async () => {
    // case 25
    mountForm({ feedback: feedback({ fields: { 'vendors[1].phone': 'Telefone inválido. Informe DDD e número.' }, focus: 'vendors[1].phone' }) })
    await flushPromises()

    const second = wrapper!.findAll('[data-part="vendor-line"]')[1]!
    expect(second.text()).toContain('Telefone inválido. Informe DDD e número.')
    expect(wrapper!.findAll('[data-part="vendor-line"]')[0]!.text()).not.toContain('Telefone inválido')
  })

  it('drops the server error of the name when the field is edited', async () => {
    // case 26
    mountForm({ feedback: feedback({ fields: { name: 'Já existe um fornecedor com este nome.' }, focus: 'name' }) })
    await flushPromises()
    expect(wrapper!.text()).toContain('Já existe um fornecedor com este nome.')

    await nameInput().setValue('Alvorada Nova')

    expect(wrapper!.text()).not.toContain('Já existe um fornecedor com este nome.')
  })

  it('does not send a save that inactivates and links together, and shows the message under the Situação', async () => {
    // case 49
    mountForm()
    await flushPromises()
    wrapper!.findComponent(ItemSearchField).vm.$emit('select', {
      item: { id: '3c2a0f5e-6f0e-4d0a-9c7e-0a1b2c3d4e5f', name: 'Leite', sku: null, category_name: 'Laticínios', unit: 'l', base_unit: 'ml', is_active: true },
      is_linked: false,
      at_supplier_limit: false,
    })
    await flushPromises()
    Array.from(document.body.querySelectorAll('button')).find((b) => b.textContent?.trim() === 'Vincular')!.click()
    await flushPromises()
    await chooseSituation('Inativo')

    await wrapper!.findAll('button').find((b) => b.text() === 'Salvar alterações')!.trigger('click')
    await flushPromises()

    expect(form().emitted('submit')).toBeUndefined()
    expect(wrapper!.text()).toContain('Fornecedor inativo não aceita novos vínculos. Reative-o ou remova os insumos novos.')
  })

  it('sends reactivating and linking together', async () => {
    // case 50
    mountForm({ supplier: { ...SUPPLIER, is_active: false } })
    await flushPromises()
    wrapper!.findComponent(ItemSearchField).vm.$emit('select', {
      item: { id: '3c2a0f5e-6f0e-4d0a-9c7e-0a1b2c3d4e5f', name: 'Leite', sku: null, category_name: 'Laticínios', unit: 'l', base_unit: 'ml', is_active: true },
      is_linked: false,
      at_supplier_limit: false,
    })
    await flushPromises()
    Array.from(document.body.querySelectorAll('button')).find((b) => b.textContent?.trim() === 'Vincular')!.click()
    await flushPromises()
    await chooseSituation('Ativo')

    await wrapper!.findAll('button').find((b) => b.text() === 'Salvar alterações')!.trigger('click')
    await flushPromises()

    const [submission] = form().emitted('submit')![0] as [{ values: { is_active: boolean }; items: { link: unknown[] } }]
    expect(submission.values.is_active).toBe(true)
    expect(submission.items.link).toHaveLength(1)
  })
})
