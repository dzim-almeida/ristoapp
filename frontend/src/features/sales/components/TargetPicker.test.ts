import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { BaseCombobox } from '@/shared/components'

import { ITEM_CHOPP, pairingProduct, PRODUCT_OPTIONS, RECIPE_CALABRESA } from '../fixtures'
import { salesService } from '../service'
import TargetPicker from './TargetPicker.vue'

let wrapper: VueWrapper | undefined

beforeEach(() => {
  vi.spyOn(salesService, 'searchProductOptions').mockResolvedValue(PRODUCT_OPTIONS)
})

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
  vi.restoreAllMocks()
})

async function mountPicker() {
  wrapper = mount(TargetPicker, {
    props: { product: pairingProduct() },
    global: { plugins: [[VueQueryPlugin, { queryClient: new QueryClient({ defaultOptions: { queries: { retry: false } } }) }]] },
  })
  await flushPromises()
  return wrapper
}

describe('TargetPicker', () => {
  it('lists recipes, resale items and the items not marked, each with its group, without Ignorar', async () => {
    // Sales 12 · case 11; Sales 17 · case 12 (D2: "Ignorar" is a button of the row)
    const view = await mountPicker()
    const combobox = view.getComponent(BaseCombobox)

    expect(combobox.props('placeholder')).toBe('Buscar ficha ou insumo')
    expect(combobox.props('options').map((option: { label: string; description?: string }) => [option.label, option.description])).toEqual([
      ['Pizza de Calabresa G', 'Ficha · REC-014 · Pizzas'],
      ['Água mineral 500 ml', 'Item de revenda · Bebidas'],
      ['Chopp Brahma', 'Insumo, ainda não é de revenda · Bebidas'],
    ])
  })

  it('searches on the server and chooses a recipe at once', async () => {
    // Sales 12 · case 11
    vi.useFakeTimers()
    const view = await mountPicker()
    const combobox = view.getComponent(BaseCombobox)

    combobox.vm.$emit('update:search', 'pizza')
    await vi.advanceTimersByTimeAsync(350)
    vi.useRealTimers()
    await flushPromises()
    expect(salesService.searchProductOptions).toHaveBeenLastCalledWith('pizza')

    combobox.vm.$emit('update:modelValue', combobox.props('options')[0])
    expect(view.emitted('choose')).toEqual([[{ target_kind: 'recipe', recipe_id: RECIPE_CALABRESA.id }]])
  })

  it('asks to mark an item that is not resale before linking it', async () => {
    // Sales 12 · case 11 (D3)
    const view = await mountPicker()
    const combobox = view.getComponent(BaseCombobox)

    combobox.vm.$emit('update:modelValue', combobox.props('options')[2])
    await flushPromises()

    expect(view.emitted('choose')).toBeUndefined()
    expect(view.get('[data-part="unmarked"]').text()).toContain('Este insumo ainda não é de revenda.')
    await view.findAll('button').find((button) => button.text() === 'Marcar como item de revenda e ligar')!.trigger('click')
    expect(view.emitted('choose')).toEqual([[{ target_kind: 'resale_item', item_id: ITEM_CHOPP.id, mark_as_resale: true }]])
  })
})
