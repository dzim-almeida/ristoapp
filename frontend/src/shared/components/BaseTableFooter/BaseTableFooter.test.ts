import { mount, type VueWrapper } from '@vue/test-utils'
import { afterEach, describe, expect, it } from 'vitest'
import { h } from 'vue'

import BaseTooltipProvider from '../BaseTooltip/BaseTooltipProvider.vue'
import BaseTableFooter from './BaseTableFooter.vue'

const NOUN = (total: number) => (total === 1 ? 'insumo' : 'insumos')

let wrapper: VueWrapper | undefined
let pages: number[] = []

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
  pages = []
})

// The arrows of the pagination are BaseIconButtons, whose tooltips need the provider
function mountFooter(props: { page: number; count: number; total: number }, note?: string) {
  wrapper = mount(
    {
      render: () =>
        h(BaseTooltipProvider, () =>
          h(
            BaseTableFooter,
            { ...props, pageSize: 10, noun: NOUN, 'onUpdate:page': (value: number) => pages.push(value) },
            note ? { note: () => h('p', { 'data-test': 'note' }, note) } : undefined,
          ),
        ),
    },
    { attachTo: document.body },
  )
  return wrapper
}

describe('BaseTableFooter', () => {
  it('shows the range of the page and the total', () => {
    // UI 15 · case 10: page 2 of 10 per page, 7 rows on it, 17 in all
    mountFooter({ page: 2, count: 7, total: 17 })
    expect(wrapper!.get('[data-part="range"]').text()).toBe('Exibindo 11 a 17 de 17 insumos')
    expect(wrapper!.get('[data-part="range"]').attributes('aria-live')).toBe('polite')
    expect(wrapper!.find('nav').exists()).toBe(true)
    // A single root, so screens can pass classes (UI-01 R7)
    expect(wrapper!.findComponent(BaseTableFooter).element.tagName).toBe('FOOTER')
  })

  it('uses the singular for one and leaves the pagination out of a single page', () => {
    // UI 15 · case 11
    mountFooter({ page: 1, count: 1, total: 1 })
    expect(wrapper!.get('[data-part="range"]').text()).toBe('Exibindo 1 a 1 de 1 insumo')
    expect(wrapper!.find('nav').exists()).toBe(false)
  })

  it('renders nothing without rows', () => {
    // UI 15 · case 12
    mountFooter({ page: 1, count: 0, total: 0 })
    expect(wrapper!.find('footer').exists()).toBe(false)
  })

  it('puts the note at the left and emits the page asked', async () => {
    // UI 15 · case 13
    mountFooter({ page: 1, count: 10, total: 30 }, 'Ordenado por validade')
    expect(wrapper!.get('[data-part="note"] [data-test="note"]').text()).toBe('Ordenado por validade')
    await wrapper!.get('button[aria-label="Próxima página"]').trigger('click')
    expect(pages).toEqual([2])
  })
})
