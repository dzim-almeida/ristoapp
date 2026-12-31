import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'

import WholeText from './WholeText.vue'

describe('WholeText', () => {
  it('keeps each amount and each code on one line, without changing the text', () => {
    const text = 'Lançamento VD-2026-006: R$ 12.047,06 de faturamento, com a ficha REC-014.'
    const wrapper = mount(WholeText, { props: { text } })

    expect(wrapper.text()).toBe(text)
    expect(wrapper.findAll('.whitespace-nowrap').map((piece) => piece.text())).toEqual(['VD-2026-006', 'R$ 12.047,06', 'REC-014'])
  })
})
