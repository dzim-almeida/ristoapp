import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { h, ref } from 'vue'

import { BaseButton, BaseInput, BaseTooltipProvider } from '@/shared/components'

import { mockScreenWidth } from '../test-support/test-screen'
import type { GroupFormItem } from '../types'
import OrderedItemsList from './OrderedItemsList.vue'

const item = (n: number, name: string, isActive = true): GroupFormItem => ({
  id: `00000000-0000-4000-8000-${String(n).padStart(12, '0')}`,
  name,
  category: 'Bebidas',
  unit: n === 3 ? 'l' : 'un',
  isActive,
})
const ITEMS = [item(1, 'Cerveja IPA'), item(2, 'Refrigerante Cola'), item(3, 'Água Mineral')]

let wrapper: VueWrapper | undefined
const model = ref<GroupFormItem[]>([])

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
  document.body.innerHTML = ''
})

async function mountList(items: GroupFormItem[] = ITEMS) {
  model.value = [...items]
  wrapper = mount(
    {
      render: () =>
        h(BaseTooltipProvider, () =>
          h(OrderedItemsList, { modelValue: model.value, 'onUpdate:modelValue': (value: GroupFormItem[]) => (model.value = value) }),
        ),
    },
    { attachTo: document.body },
  )
  await flushPromises()
}

const rows = () => wrapper!.findAll('[data-part="item-row"]')
const names = () => rows().map((row) => row.get('[data-part="item-name"]').text())
const ordinals = () => rows().map((row) => row.get('[data-part="ordinal"]').text())
const button = (label: string) => wrapper!.findAll('button').find((node) => node.attributes('aria-label') === label)!

describe('OrderedItemsList', () => {
  it('moves an item down with the arrow and the ordinals follow', async () => {
    // Stock-Count 08 · case 11
    await mountList()

    expect(ordinals()).toEqual(['1º', '2º', '3º'])
    expect(rows()[2]!.text()).toContain('Bebidas · L')
    await button('Mover Cerveja IPA para baixo').trigger('click')
    await flushPromises()

    expect(names()).toEqual(['Refrigerante Cola', 'Cerveja IPA', 'Água Mineral'])
    expect(ordinals()).toEqual(['1º', '2º', '3º'])
    expect(button('Mover Refrigerante Cola para cima').attributes('aria-disabled')).toBe('true')
    expect(button('Mover Água Mineral para baixo').attributes('aria-disabled')).toBe('true')
  })

  it('moves the 3rd item to the 1st by dragging and announces it', async () => {
    // Stock-Count 08 · case 12
    await mountList()

    await rows()[2]!.trigger('dragstart')
    await rows()[0]!.trigger('dragover')
    await rows()[0]!.trigger('drop')
    await flushPromises()

    expect(names()).toEqual(['Água Mineral', 'Cerveja IPA', 'Refrigerante Cola'])
    expect(wrapper!.get('[aria-live="polite"]').text()).toBe('Água Mineral movido para a posição 1.')
  })

  it('removes one item, and all of them after the confirmation', async () => {
    // Stock-Count 08 · case 13
    await mountList()

    await button('Remover Refrigerante Cola').trigger('click')
    await flushPromises()
    expect(names()).toEqual(['Cerveja IPA', 'Água Mineral'])

    await wrapper!.findAll('button').find((node) => node.text() === 'Remover todos')!.trigger('click')
    await flushPromises()
    const dialog = document.querySelector('[role="alertdialog"]')!
    expect(dialog.textContent).toContain('Remover todos os insumos do grupo?')
    expect(model.value).toHaveLength(2)
    ;[...dialog.querySelectorAll('button')].find((node) => node.textContent?.trim() === 'Remover todos')!.click()
    await flushPromises()

    expect(model.value).toEqual([])
  })

  it('filters what is seen without changing the order nor the ordinals', async () => {
    // Stock-Count 08 · case 14
    await mountList()

    wrapper!.getComponent(BaseInput).vm.$emit('update:modelValue', 'cola')
    await flushPromises()

    expect(names()).toEqual(['Refrigerante Cola'])
    expect(ordinals()).toEqual(['2º'])
    expect(model.value.map((entry) => entry.name)).toEqual(['Cerveja IPA', 'Refrigerante Cola', 'Água Mineral'])
  })

  it('highlights an inactive item with the red text', async () => {
    // Stock-Count 08 · case 15
    await mountList([ITEMS[0]!, item(4, 'Licor Antigo', false)])

    const inactive = rows()[1]!
    expect(inactive.classes().join(' ')).toContain('bg-danger-soft')
    expect(inactive.get('[data-part="inactive"]').text()).toBe('Insumo inativo: remova para salvar')
    expect(inactive.get('[data-part="inactive"]').classes()).toContain('text-danger-text')
  })

  it('adds with a secondary button: the primary one is the save of the form (Stock-Count 14 · case 12)', async () => {
    const variants = () =>
      wrapper!
        .findAllComponents(BaseButton)
        .filter((node) => node.text() === 'Adicionar insumos')
        .map((node) => node.props('variant'))
    await mountList()
    expect(variants()).toEqual(['secondary'])
    wrapper!.unmount()

    await mountList([])
    expect(variants()).toEqual(['secondary', 'secondary'])
  })

  it('counts the items and shows the empty state', async () => {
    await mountList()
    expect(wrapper!.get('[data-part="count"]').text()).toBe('3 insumos no grupo')
    wrapper!.unmount()

    await mountList([])
    expect(wrapper!.text()).toContain('Nenhum insumo no grupo')
    expect(wrapper!.text()).toContain('Adicione ao menos um insumo para poder salvar o grupo.')
  })
})

describe('OrderedItemsList on a phone (Stock-Count 13)', () => {
  afterEach(() => vi.unstubAllGlobals())

  it('orders by the arrows only: no handle and no dragging on a phone', async () => {
    // Stock-Count 13 · case 16
    mockScreenWidth(390)
    await mountList()

    expect(rows().map((row) => row.attributes('draggable'))).toEqual(['false', 'false', 'false'])
    expect(wrapper!.find('[data-part="drag-handle"]').exists()).toBe(false)
    expect(button('Mover Cerveja IPA para baixo').exists()).toBe(true)
  })

  it('keeps the dragging off the phone', async () => {
    // Stock-Count 13 · case 16
    mockScreenWidth(1280)
    await mountList()

    expect(rows().map((row) => row.attributes('draggable'))).toEqual(['true', 'true', 'true'])
    expect(wrapper!.findAll('[data-part="drag-handle"]')).toHaveLength(3)
  })
})
