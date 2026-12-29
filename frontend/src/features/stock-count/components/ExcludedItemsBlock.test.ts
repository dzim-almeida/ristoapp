import { mount, type VueWrapper } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeEach, describe, expect, it } from 'vitest'

import { executionItem } from '../test-support/fixtures'
import ExcludedItemsBlock from './ExcludedItemsBlock.vue'

let wrapper: VueWrapper | undefined

beforeEach(() => {
  setActivePinia(createPinia())
})

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
  document.body.innerHTML = ''
})

describe('ExcludedItemsBlock', () => {
  it('lists an excluded item with who excluded it and why', () => {
    // Stock-Count 11 · case 42
    const block = mount(ExcludedItemsBlock, {
      props: {
        items: [
          executionItem({
            status: 'excluded',
            item: { ...executionItem().item, name: 'Água com Gás 500 ml' },
            excluded: { reason: 'Garrafa quebrada, item descontinuado.', by: 'Carlos André', at: '2026-11-24T12:00:00Z' },
          }),
        ],
      },
    })
    expect(block.text()).toContain('Itens excluídos (1)')
    expect(block.text()).toContain('· ficam fora dos totais e do envio')
    expect(block.get('[data-part="excluded-item"]').text()).toBe('Água com Gás 500 mlExcluído por Carlos André: "Garrafa quebrada, item descontinuado."Excluído')
  })
})
