import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'

import BaseQrCode from './BaseQrCode.vue'

const LINK = 'https://app.ristoapp.com.br/l/7d0f3c4e-1a2b-4c5d-8e9f-0a1b2c3d4e5f?p=2&q=2L'

describe('BaseQrCode', () => {
  it('draws an SVG for the value and redraws it when the value changes', async () => {
    // case 1
    const wrapper = mount(BaseQrCode, { props: { value: LINK, label: 'QR Code do lote' } })
    const svg = wrapper.get('svg')
    const first = svg.get('path').attributes('d')
    expect(first).toMatch(/^M\d+ \d+h1v1h-1z/)
    expect(svg.attributes('viewBox')).toMatch(/^0 0 \d+ \d+$/)

    await wrapper.setProps({ value: `${LINK}x` })
    expect(wrapper.get('path').attributes('d')).not.toBe(first)
  })

  it('has the alternative text', () => {
    // case 2
    const wrapper = mount(BaseQrCode, { props: { value: LINK, label: 'QR Code do lote' } })
    expect(wrapper.attributes('role')).toBe('img')
    expect(wrapper.attributes('aria-label')).toBe('QR Code do lote')
    expect(wrapper.get('svg').attributes('aria-hidden')).toBe('true')
  })

  it('takes the size in pixels when given, and the size of its box otherwise', async () => {
    const wrapper = mount(BaseQrCode, { props: { value: LINK, label: 'QR', size: 84 } })
    expect(wrapper.attributes('style')).toContain('width: 84px')
    await wrapper.setProps({ size: undefined })
    expect(wrapper.classes()).toContain('size-full')
  })
})
