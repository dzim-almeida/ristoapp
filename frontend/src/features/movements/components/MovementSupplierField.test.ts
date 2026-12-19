import { flushPromises, mount } from '@vue/test-utils'
import { afterEach, describe, expect, it } from 'vitest'
import { h, ref } from 'vue'
import { createMemoryHistory, createRouter } from 'vue-router'

import { BaseTooltipProvider } from '@/shared/components'

import { ITEM_ID, SUPPLIER_ID, entrySupplier } from '../fixtures'
import type { EntrySupplier } from '../types'
import MovementSupplierField from './MovementSupplierField.vue'

const OTHER = '7a2d1c63-2d3e-4f40-9b5c-6d7e8f9a0b1c'
const TWO = [entrySupplier(), entrySupplier({ price: null, supplier: { id: OTHER, name: 'Laticínios Boa Vista', is_active: true } })]

interface Props {
  suppliers?: EntrySupplier[]
  loading?: boolean
  failed?: boolean
  modelValue?: string | null
  disabled?: boolean
  error?: string
}

async function mountField(props: Props = {}) {
  const router = createRouter({
    history: createMemoryHistory(),
    routes: [
      { path: '/', component: { render: () => null } },
      { path: '/estoque/insumos/:itemId', name: 'estoque-insumo', component: { render: () => null } },
    ],
  })
  await router.push('/')
  const model = ref<string | null>(props.modelValue ?? null)
  const suppliers = ref<EntrySupplier[]>(props.suppliers ?? TWO)
  const events: { update: (string | null)[]; retry: number } = { update: [], retry: 0 }
  const wrapper = mount(
    {
      render: () =>
        h(BaseTooltipProvider, () =>
          h(MovementSupplierField, {
            itemId: ITEM_ID,
            suppliers: suppliers.value,
            loading: props.loading,
            failed: props.failed,
            modelValue: model.value,
            disabled: props.disabled,
            error: props.error,
            'onUpdate:modelValue': (value: string | null) => {
              events.update.push(value)
              model.value = value
            },
            onRetry: () => events.retry++,
          }),
        ),
    },
    { attachTo: document.body, global: { plugins: [router] } },
  )
  await flushPromises()
  return { wrapper, events, suppliers, model }
}

const select = (wrapper: ReturnType<typeof mount>) => wrapper.findComponent({ name: 'BaseSelect' })

afterEach(() => {
  document.body.innerHTML = ''
})

describe('MovementSupplierField', () => {
  it('28 and 38: offers "Sem fornecedor" and the suppliers with the price, or "sem preço"', async () => {
    const { wrapper } = await mountField()
    const labels = (select(wrapper).props('options') as { label: string }[]).map((option) => option.label)
    expect(labels).toEqual(['Sem fornecedor', 'Hortifrúti São José — R$ 5,20 / kg', 'Laticínios Boa Vista — sem preço'])
    expect(select(wrapper).props('modelValue')).toBeNull()
  })

  it('29 and 30: choosing a supplier emits its id; going back emits null', async () => {
    const { wrapper, events } = await mountField()
    select(wrapper).vm.$emit('update:modelValue', SUPPLIER_ID)
    select(wrapper).vm.$emit('update:modelValue', null)
    expect(events.update).toEqual([SUPPLIER_ID, null])
  })

  it('31: while loading it is off, with the loading text', async () => {
    const { wrapper } = await mountField({ loading: true, suppliers: [] })
    expect(select(wrapper).props('disabled')).toBe(true)
    expect(select(wrapper).props('placeholder')).toBe('Carregando fornecedores…')
  })

  it('32: on a failed read it shows the text and "Tentar novamente", which asks again', async () => {
    const { wrapper, events } = await mountField({ failed: true, suppliers: [] })
    const note = wrapper.get('[data-part="supplier-load-error"]')
    expect(note.text()).toContain('Não foi possível carregar os fornecedores. Você pode registrar sem fornecedor.')
    await note.get('button').trigger('click')
    expect(events.retry).toBe(1)
    expect(select(wrapper).props('disabled')).toBe(true)
  })

  it('33: with no active supplier it is off, with the text and the link to the item', async () => {
    const { wrapper } = await mountField({ suppliers: [] })
    expect(select(wrapper).props('disabled')).toBe(true)
    const note = wrapper.get('[data-part="supplier-empty"]')
    expect(note.text()).toContain('Nenhum fornecedor ativo vinculado a este insumo.')
    expect(note.get('a').attributes('href')).toBe(`/estoque/insumos/${ITEM_ID}`)
    expect(note.get('a').text()).toBe('Vincular no detalhe do insumo')
  })

  it('34: shows the error of the server under the field', async () => {
    const { wrapper } = await mountField({ error: 'Este fornecedor está inativo. Escolha outro ou registre sem fornecedor.' })
    expect(wrapper.text()).toContain('Este fornecedor está inativo. Escolha outro ou registre sem fornecedor.')
  })

  it('35: disabled turns the select off', async () => {
    const { wrapper } = await mountField({ disabled: true })
    expect(select(wrapper).props('disabled')).toBe(true)
  })

  it('36: a chosen supplier that left the list goes back to null', async () => {
    const { suppliers, events } = await mountField({ modelValue: SUPPLIER_ID })
    suppliers.value = [TWO[1]!]
    await flushPromises()
    expect(events.update).toEqual([null])
  })

  it('37: the field is named "Fornecedor (opcional)"', async () => {
    const { wrapper } = await mountField()
    expect(wrapper.text()).toContain('Fornecedor (opcional)')
  })
})
