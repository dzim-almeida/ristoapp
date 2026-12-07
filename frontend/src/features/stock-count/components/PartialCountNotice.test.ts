import { mount, type VueWrapper } from '@vue/test-utils'
import { afterEach, describe, expect, it } from 'vitest'

import PartialCountNotice from './PartialCountNotice.vue'

let wrapper: VueWrapper | undefined

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
})

describe('PartialCountNotice (the "Aviso · Contagem parcial", G02n)', () => {
  it('says the count closes no cycle and that the CMV needs a complete count, with the counted items below', () => {
    // Stock-Count 32 · case 13 (§10.7; G02n, approved 2026-12-07)
    wrapper = mount(PartialCountNotice, { props: { items: 3 } })
    expect(wrapper.get('[data-part="title"]').text()).toBe('Contagem parcial: não fecha ciclo')
    expect(wrapper.get('[data-part="partial-notice"]').text()).toContain(
      'O CMV só fecha com uma contagem completa. Abaixo, o consumo dos 3 itens contados.',
    )
  })

  it('uses the singular for one counted item', () => {
    // Stock-Count 32 · case 13 (§10.7)
    wrapper = mount(PartialCountNotice, { props: { items: 1 } })
    expect(wrapper.get('[data-part="partial-notice"]').text()).toContain('Abaixo, o consumo do item contado.')
  })

  it('leaves the counted-items sentence out when no item was counted, and shows no value', () => {
    // Stock-Count 32 · case 13 (§10.7): no value in the notice
    wrapper = mount(PartialCountNotice, { props: { items: 0 } })
    const text = wrapper.get('[data-part="partial-notice"]').text()
    expect(text).toContain('O CMV só fecha com uma contagem completa.')
    expect(text).not.toMatch(/Abaixo|itens contados/)
    expect(text).not.toMatch(/R\$/)
  })
})
