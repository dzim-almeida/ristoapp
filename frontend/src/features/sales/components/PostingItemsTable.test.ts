import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { afterEach, describe, expect, it } from 'vitest'
import { h } from 'vue'

import { BaseSelect, BaseTooltipProvider } from '@/shared/components'

import { postingDetail } from '../fixtures'
import PostingItemsTable from './PostingItemsTable.vue'

let wrapper: VueWrapper | undefined

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
})

const rowOf = (name: string) => wrapper!.findAll('tbody tr').find((row) => row.text().includes(name))!

describe('PostingItemsTable', () => {
  it('shows INSUMO, ESPERADO and VALOR, six rows a page (frame K03)', async () => {
    // Sales 21 · case 10
    wrapper = mount({ render: () => h(BaseTooltipProvider, () => h(PostingItemsTable, { items: postingDetail().items })) }, { attachTo: document.body })

    expect(wrapper.findAll('thead th').map((header) => header.text())).toEqual(['Insumo', 'Esperado', 'Valor'])
    expect(wrapper.findAll('tbody tr')).toHaveLength(6)
    expect(rowOf('Frango (peito)').get('[data-part="subtitle"]').text()).toBe('Proteínas · comprado')
    expect(rowOf('Frango (peito)').get('[data-part="expected"]').text()).toBe('8,7 kg')
    expect(rowOf('Frango (peito)').get('[data-part="value"]').text()).toBe('R$ 217,50')
    expect(rowOf('Chopp claro 350 ml').get('[data-part="subtitle"]').text()).toBe('Bebidas · revenda')
    expect(wrapper.text()).not.toMatch(/Saldo|Custo médio|divergência/)
    expect(wrapper.get('[data-part="range"]').text()).toBe('Exibindo 1 a 6 de 7 insumos')

    const kind = wrapper.findAllComponents(BaseSelect).find((select) => select.props('label') === 'Filtrar por tipo')!
    kind.vm.$emit('update:modelValue', 'semi_prepared')
    await flushPromises()
    expect(wrapper.findAll('tbody tr').map((row) => row.get('[data-part="name"]').text())).toEqual(['Molho da casa'])

    kind.vm.$emit('update:modelValue', null)
    await wrapper.get('input[type="search"]').setValue('frango')
    await flushPromises()
    expect(wrapper.findAll('tbody tr')).toHaveLength(1)
  })
})
