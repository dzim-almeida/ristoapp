import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'

import BaseLabel from './BaseLabel.vue'
import type { BaseLabelProps } from './BaseLabel.vue'

const LABEL: BaseLabelProps = {
  title: 'MOLHO DE TOMATE BASE - 2 L',
  lotLine: 'Lote OP-2026-084',
  portionLine: 'Porção 2 de 4',
  producedLine: 'Fabricação: 03/11/26 14:32',
  expiryLine: 'VALIDADE 06/11/26 14:32',
  conservationLine: 'Refrigerado (até 4 °C)',
  qrValue: 'https://app.ristoapp.com.br/l/7d0f3c4e-1a2b-4c5d-8e9f-0a1b2c3d4e5f?p=2&q=2L',
  footerLines: ['Resp.: Ana Souza · Lote 9,5 L', 'Restaurante Bella Massa'],
}

describe('BaseLabel', () => {
  it('shows every line of the label', () => {
    // case 3
    const wrapper = mount(BaseLabel, { props: LABEL })
    for (const line of [
      LABEL.title,
      LABEL.lotLine,
      LABEL.portionLine!,
      LABEL.producedLine,
      LABEL.expiryLine,
      LABEL.conservationLine!,
      ...LABEL.footerLines,
    ]) {
      expect(wrapper.text()).toContain(line)
    }
    expect(wrapper.find('svg').exists()).toBe(true)
  })

  it('is one image for screen readers, named by its main lines', () => {
    const wrapper = mount(BaseLabel, { props: LABEL })
    expect(wrapper.attributes('role')).toBe('img')
    expect(wrapper.attributes('aria-label')).toBe(
      'Etiqueta: MOLHO DE TOMATE BASE - 2 L, Porção 2 de 4, VALIDADE 06/11/26 14:32',
    )
  })

  it('boxes the expiry line', () => {
    // case 4
    const wrapper = mount(BaseLabel, { props: LABEL })
    const expiry = wrapper.get('[data-part="expiry"]')
    expect(expiry.text()).toBe(LABEL.expiryLine)
    expect(expiry.classes()).toContain('label-expiry')
  })

  it('cuts a long title with an ellipsis on one line', () => {
    // case 5
    const long = 'CREME DE CONFEITEIRO COM BAUNILHA DE MADAGASCAR - 1,5 KG'
    const wrapper = mount(BaseLabel, { props: { ...LABEL, title: long } })
    const title = wrapper.get('[data-part="title"]')
    expect(title.classes()).toContain('truncate')
    expect(title.attributes('title')).toBe(long)
  })

  it('sizes itself in millimetres, scaled without changing the proportions', async () => {
    // case 6
    const wrapper = mount(BaseLabel, { props: LABEL })
    expect(wrapper.attributes('style')).toContain('--label-mm: 1mm')
    await wrapper.setProps({ scale: 1.9 })
    expect(wrapper.attributes('style')).toContain('--label-mm: 1.9mm')
  })
})
