import { flushPromises, mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'
import { h } from 'vue'

import { BaseTooltipProvider } from '@/shared/components'

import { postingDetail, postingItem } from '../fixtures'
import PostingItemsTable from './PostingItemsTable.vue'

describe('PostingItemsTable', () => {
  it('shows what was written off, the shortfalls and six rows a page', async () => {
    // Sales 14 · case 12
    const items = [...postingDetail().items, postingItem({ item_id: '00000000-0000-4000-8000-000000000099', name: 'Sal' })]
    const wrapper = mount({ render: () => h(BaseTooltipProvider, () => h(PostingItemsTable, { items })) }, { attachTo: document.body })
    const rows = () => wrapper.findAll('tbody tr')

    expect(rows()).toHaveLength(6)
    expect(rows()[0]!.findAll('td').map((cell) => cell.text())).toEqual(['Farinha de trigoSecos', '−11,3 kg', 'R$ 113,00', '28,7 kg', 'Baixado'])
    const chicken = rows().find((row) => row.text().includes('Frango'))!
    expect(chicken.text()).toContain('Divergência')
    expect(chicken.text()).toContain('faltaram 2,3 kg')
    expect(rows().find((row) => row.text().includes('Chopp'))!.get('[data-part="subtitle"]').text()).toBe('Revenda · Bebidas')
    expect(rows().find((row) => row.text().includes('Molho da casa'))!.get('[data-part="subtitle"]').text()).toBe('Semi-preparado')
    expect(wrapper.text()).toContain('Página 1 de 2')
    expect(wrapper.text()).toContain('Exibindo 8 insumos')

    await wrapper.findAll('nav button').at(-1)!.trigger('click')
    await flushPromises()
    expect(rows().map((row) => row.text())).toHaveLength(2)
    wrapper.unmount()
  })
})
