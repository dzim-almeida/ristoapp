import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { afterEach, describe, expect, it } from 'vitest'
import { defineComponent, h } from 'vue'

import { BaseTooltipProvider } from '@/shared/components'

import type { SaveFeedback, Supplier } from '../types'
import SupplierEditForm from './SupplierEditForm.vue'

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

function mountForm(props: { feedback?: SaveFeedback } = {}) {
  const Host = defineComponent({
    setup: () => () => h(BaseTooltipProvider, () => h(SupplierEditForm, { supplier: SUPPLIER, feedback: props.feedback ?? null })),
  })
  wrapper = mount(Host, { attachTo: document.body })
  return wrapper
}

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
  document.body.innerHTML = ''
})

const form = () => wrapper!.findComponent(SupplierEditForm)
const nameInput = () => wrapper!.get('input[name="name"]')
const feedback = (overrides: Partial<SaveFeedback>): SaveFeedback => ({ alert: null, fields: {}, stale: false, notFound: false, focus: null, ...overrides })

describe('SupplierEditForm (Purchasing 03 §9.1)', () => {
  it('shows the name, the description, the situation and the vendors of the supplier', () => {
    // case 21
    mountForm()

    expect((nameInput().element as HTMLInputElement).value).toBe('Distribuidora Alvorada')
    expect((wrapper!.get('textarea[name="description"]').element as HTMLTextAreaElement).value).toBe('Entregas às terças')
    expect(wrapper!.text()).toContain('Situação')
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

    await wrapper!.findAll('[role="radio"]').find((radio) => radio.text() === 'Inativo')!.trigger('click')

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
})
