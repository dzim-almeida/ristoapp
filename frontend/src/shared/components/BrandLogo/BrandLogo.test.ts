import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'

import BrandLogo from './BrandLogo.vue'

describe('BrandLogo', () => {
  it('is an image with alt text and explicit dimensions', () => {
    // case 26
    const wrapper = mount(BrandLogo)

    const img = wrapper.get('img')
    expect(img.attributes('alt')).toBe('RistoApp')
    expect(img.attributes('height')).toBe('32')
    expect(img.attributes('width')).toBe('133') // 166×40 artwork at 32 px
    expect(img.attributes('src')).toContain('logo.svg')
  })

  it('uses the dark background artwork', () => {
    // case 27
    const wrapper = mount(BrandLogo, { props: { variant: 'on-dark', size: 'lg' } })

    const img = wrapper.get('img')
    expect(img.attributes('src')).toContain('logo-on-dark.svg')
    expect(img.attributes('height')).toBe('40')
    expect(img.attributes('width')).toBe('166')
  })
})
