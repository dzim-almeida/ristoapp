import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { defineComponent, h } from 'vue'

import { BaseTooltipProvider } from '@/shared/components'

import type { SupplierFeedback, SupplierFormValues } from '../types'
import SupplierCreateForm from './SupplierCreateForm.vue'

let wrapper: VueWrapper | undefined

function mountForm(props: { isPending?: boolean; submit?: (values: SupplierFormValues) => Promise<SupplierFeedback | null> } = {}) {
  const submit = props.submit ?? vi.fn().mockResolvedValue(null)
  const Host = defineComponent({
    setup: () => () => h(BaseTooltipProvider, () => h(SupplierCreateForm, { isPending: props.isPending ?? false, submit })),
  })
  wrapper = mount(Host, { attachTo: document.body })
  return { submit }
}

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
  document.body.innerHTML = ''
})

const submitButton = () => wrapper!.findAll('button').find((button) => button.text().includes('Cadastrar fornecedor'))!
const nameInput = () => wrapper!.get('input[name="name"]')

async function fill(name: string): Promise<void> {
  await nameInput().setValue(name)
  await nameInput().trigger('blur')
}

describe('SupplierCreateForm (Purchasing 02 §9.4)', () => {
  it('shows the name error, focuses the name and does not submit an empty form', async () => {
    // case 19
    const { submit } = mountForm()

    await wrapper!.get('form').trigger('submit')
    await flushPromises()

    expect(wrapper!.text()).toContain('Informe o nome do fornecedor.')
    expect(document.activeElement).toBe(nameInput().element)
    expect(submit).not.toHaveBeenCalled()
  })

  it('submits the values of a valid form', async () => {
    // case 20
    const { submit } = mountForm()
    await fill('Distribuidora Alvorada')

    await wrapper!.get('form').trigger('submit')
    await flushPromises()

    expect(submit).toHaveBeenCalledTimes(1)
    expect(vi.mocked(submit).mock.calls[0]![0]).toMatchObject({ name: 'Distribuidora Alvorada', description: '', vendors: [] })
  })

  it('puts the button in loading and refuses to submit while pending', async () => {
    // case 20
    const { submit } = mountForm({ isPending: true })
    await fill('Distribuidora Alvorada')

    await wrapper!.get('form').trigger('submit')
    await flushPromises()

    expect(submit).not.toHaveBeenCalled()
    expect(submitButton().attributes('disabled') ?? submitButton().attributes('aria-busy')).toBeDefined()
  })

  it('counts the description characters', async () => {
    // case 21
    mountForm()

    await wrapper!.get('textarea[name="description"]').setValue('Entregas às terças')

    expect(wrapper!.text()).toContain('18/500')
  })

  it('shows the alert of the feedback and drops the field error of the server when the field is edited', async () => {
    // case 22
    const submit = vi
      .fn()
      .mockResolvedValueOnce({ alert: null, fields: { name: 'Já existe um fornecedor com este nome.' }, focus: 'name' })
      .mockResolvedValueOnce({ alert: 'Sem conexão com o servidor.', fields: {}, focus: null })
    mountForm({ submit })
    await fill('Alvorada')

    await wrapper!.get('form').trigger('submit')
    await flushPromises()
    expect(wrapper!.text()).toContain('Já existe um fornecedor com este nome.')

    await nameInput().setValue('Alvorada Nova')
    expect(wrapper!.text()).not.toContain('Já existe um fornecedor com este nome.')

    await wrapper!.get('form').trigger('submit')
    await flushPromises()
    expect(wrapper!.text()).toContain('Sem conexão com o servidor.')
  })

  it('tells the parent when the form has typed data', async () => {
    mountForm()
    expect(wrapper!.findComponent(SupplierCreateForm).emitted('dirtyChange')![0]).toEqual([false])

    await nameInput().setValue('Alvorada')

    expect(wrapper!.findComponent(SupplierCreateForm).emitted('dirtyChange')!.at(-1)).toEqual([true])
  })
})
