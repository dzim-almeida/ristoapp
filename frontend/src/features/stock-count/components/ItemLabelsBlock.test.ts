import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount } from '@vue/test-utils'
import { afterEach, describe, expect, it, vi } from 'vitest'

import { BaseDecimalInput } from '@/shared/components'

import { countLabel, ITEM_LABELS, POT_LABEL, SEMI_ITEM } from '../test-support/fixtures'
import { stockCountService } from '../service'
import type { ExecutionItem } from '../types'
import ItemLabelsBlock from './ItemLabelsBlock.vue'

const ID = 'b5c6d7e8-f9a0-4b1c-8d2e-3f4a5b6c7d8e'

async function mountBlock(item: ExecutionItem, editable = true) {
  const wrapper = mount(ItemLabelsBlock, {
    props: { executionId: ID, item, editable },
    global: { plugins: [[VueQueryPlugin, { queryClient: new QueryClient({ defaultOptions: { queries: { retry: false } } }) }]] },
  })
  await flushPromises()
  return wrapper
}

afterEach(() => vi.restoreAllMocks())

describe('ItemLabelsBlock', () => {
  it('shows the chips, the used one in amber with its text, and removes one with "×"', async () => {
    // Stock-Count 19 · case 09
    vi.spyOn(stockCountService, 'listItemLabels').mockResolvedValue(ITEM_LABELS)
    const remove = vi.spyOn(stockCountService, 'removeItemLabel').mockResolvedValue()
    const wrapper = await mountBlock({ ...SEMI_ITEM, labels_read: 3 })

    expect(wrapper.get('[data-part="labels-heading"]').text()).toBe('3 etiquetas lidas')
    const chips = wrapper.findAll('[data-part="label-chips"] li')
    expect(chips.map((chip) => chip.attributes('data-state'))).toEqual(['read', 'read', 'used'])
    expect(chips[2]!.text()).toContain('já usada')
    expect(wrapper.get('[data-part="used-note"]').text()).toBe('Porção 3 está como usada e foi achada na geladeira: o administrador decide na conferência.')
    expect(wrapper.text()).not.toMatch(/\d+,\d+ kg/)

    await wrapper.get('[aria-label="Remover Porção 1 L-0231"]').trigger('click')
    await flushPromises()
    expect(remove).toHaveBeenCalledWith(ID, SEMI_ITEM.id, ITEM_LABELS[0]!.portion_id)
  })

  it('in the open count, the labels not read show faded and without "×"; the reader sees no "×"', async () => {
    // Stock-Count 19 · case 09
    vi.spyOn(stockCountService, 'listItemLabels').mockResolvedValue([countLabel(), countLabel({ portion_id: 'b1c2d3e4-f5a6-4b7c-8d8e-9f0a1b2c3d4e', label: 'Porção 2', read_at: null, read_by_name: null })])
    const wrapper = await mountBlock({ ...SEMI_ITEM, labels_read: 1, expected: '1.000' } as ExecutionItem)
    const chips = wrapper.findAll('[data-part="label-chips"] li')
    expect(chips.map((chip) => chip.attributes('data-state'))).toEqual(['read', 'missing'])
    expect(chips[1]!.find('[data-part="remove-label"]').exists()).toBe(false)

    const reader = await mountBlock({ ...SEMI_ITEM, labels_read: 1 }, false)
    expect(reader.find('[data-part="remove-label"]').exists()).toBe(false)
  })

  it('reads the pot again with the new weight', async () => {
    // Stock-Count 19 · D4
    vi.spyOn(stockCountService, 'listItemLabels').mockResolvedValue([POT_LABEL])
    const read = vi.spyOn(stockCountService, 'readCountLabel').mockResolvedValue({ label: POT_LABEL, item: { id: SEMI_ITEM.id, name: 'x', status: 'counted', version: 3 } })
    const wrapper = await mountBlock({ ...SEMI_ITEM, labels_read: 1, pots_weighed: 1 })
    expect(wrapper.text()).toContain('Lote inteiro: ao ler a etiqueta, o peso do pote é pedido.')
    expect(wrapper.text()).toContain('Pote lido e pesado')

    wrapper.findComponent(BaseDecimalInput).vm.$emit('update:modelValue', '1.4')
    await flushPromises()
    await wrapper.get('[data-part="pot"] input').trigger('keydown', { key: 'Enter' })
    await flushPromises()
    expect(read).toHaveBeenCalledWith(ID, { code: 'L-0240', weight: '1.400', weight_unit: 'kg' })
  })

  it('says no label was read and asks nothing in the blind count', async () => {
    const list = vi.spyOn(stockCountService, 'listItemLabels')
    const wrapper = await mountBlock({ ...SEMI_ITEM, labels_read: 0 })
    expect(wrapper.get('[data-part="labels-heading"]').text()).toBe('Nenhuma etiqueta lida')
    expect(list).not.toHaveBeenCalled()
  })

  it('says how many labels of the open count are missing (Figma 1881)', async () => {
    vi.spyOn(stockCountService, 'listItemLabels').mockResolvedValue(ITEM_LABELS)
    const open = { ...SEMI_ITEM, labels_read: 2, expected: '4.000' } as ExecutionItem
    const wrapper = await mountBlock(open)
    const total = ITEM_LABELS.length
    expect(wrapper.get('[data-part="labels-heading"]').text()).toBe(`2 de ${total} etiquetas lidas · faltam ${total - 2}`)
    wrapper.unmount()

    const none = await mountBlock({ ...open, labels_read: 0 } as ExecutionItem)
    expect(none.get('[data-part="labels-heading"]').text()).toBe(`Nenhuma das ${total} etiquetas lida · faltam ${total}`)
  })

  it('has no field on the phone: the weight is text, and it changes by reading the label again', async () => {
    // Stock-Count 70 · case 16
    vi.spyOn(stockCountService, 'listItemLabels').mockResolvedValue([POT_LABEL])
    const wrapper = await mountBlock({ ...SEMI_ITEM, labels_read: 1 })
    await wrapper.setProps({ touch: true })
    expect(wrapper.findComponent(BaseDecimalInput).exists()).toBe(false)
    expect(wrapper.get('[data-part="pot-weight-text"]').text()).toMatch(/^[\d,]+ kg$/)
    expect(wrapper.text()).toContain('leia a etiqueta dele de novo')
  })
})
