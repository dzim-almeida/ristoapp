import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'

import ReviewTableInsights from './ReviewTableInsights.vue'

const base = { labelsMissing: 3, itemsWithoutDifference: 112, itemsCounted: 148 }

describe('ReviewTableInsights', () => {
  it('in the review, asks to classify the labels not found, and says "Estoque atual" (F01n-3, D8)', () => {
    // Stock-Count 32 §10.2 · frame F01n-3
    const wrapper = mount(ReviewTableInsights, { props: { ...base, review: true, notFound: { total: 3, discarded: 0, unread: 0 } } })
    expect(wrapper.get('[data-part="labels-missing"]').text()).toContain('3 etiquetas não encontradas')
    expect(wrapper.get('[data-part="labels-missing"]').text()).toContain('Classifique cada uma: descartada ou saída sem leitura.')
    expect(wrapper.get('[data-part="without-difference"]').text()).toContain('Iguais ao estoque atual')
  })

  it('in the review, once every label not found is classified, says which way (F02n)', () => {
    // Stock-Count 32 §10.2 · frame F02n
    const wrapper = mount(ReviewTableInsights, { props: { ...base, review: true, notFound: { total: 3, discarded: 1, unread: 2 } } })
    expect(wrapper.get('[data-part="labels-missing"]').text()).toContain('3 etiquetas classificadas')
    expect(wrapper.get('[data-part="labels-missing"]').text()).toContain('Pendência concluída: 1 descartada e 2 saídas sem leitura.')
  })

  it('keeps the text of the result as it is, with "Estoque atual" (Stock-Count 32 §10.4 leaves the rest for later)', () => {
    const wrapper = mount(ReviewTableInsights, { props: base })
    expect(wrapper.get('[data-part="labels-missing"]').text()).toContain('3 etiquetas sem leitura')
    expect(wrapper.get('[data-part="without-difference"]').text()).toContain('Iguais ao estoque atual')
    // The same strip as the review, at the top of the card (the foot is gone)
    expect(wrapper.get('[data-part="table-insights"]').classes()).toContain('border-b')
  })
})
