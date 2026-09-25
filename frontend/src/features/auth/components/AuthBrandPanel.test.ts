import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'

import AuthBrandPanel from './AuthBrandPanel.vue'

describe('AuthBrandPanel', () => {
  it('does not render the statistics block without stats', () => {
    // case 35
    const wrapper = mount(AuthBrandPanel, { props: { stats: [] } })

    expect(wrapper.find('dl').exists()).toBe(false)
  })

  it('renders each statistic as a term/description pair', () => {
    // case 36
    const wrapper = mount(AuthBrandPanel, {
      props: {
        stats: [
          { value: '+1.200', label: 'Restaurantes ativos' },
          { value: '99.9%', label: 'Sincronização em tempo real' },
        ],
      },
    })

    const dl = wrapper.get('dl')
    expect(dl.findAll('dt').map((dt) => dt.text())).toEqual(['Restaurantes ativos', 'Sincronização em tempo real'])
    expect(dl.findAll('dd').map((dd) => dd.text())).toEqual(['+1.200', '99.9%'])
  })

  it('treats the background photo as decorative', () => {
    // case 37
    const wrapper = mount(AuthBrandPanel)

    expect(wrapper.get('img[data-part="photo"]').attributes('alt')).toBe('')
  })

  it('only offers the photo to wide screens, so phones never download it', () => {
    const wrapper = mount(AuthBrandPanel)

    const source = wrapper.get('picture source')
    expect(source.attributes('media')).toBe('(min-width: 1024px)')
    expect(source.attributes('srcset')).toContain('login-panel.webp')
    expect(wrapper.get('img[data-part="photo"]').attributes('src')).not.toContain('login-panel')
  })

  it('shows the brand, the badge and the quote', () => {
    const wrapper = mount(AuthBrandPanel)

    expect(wrapper.get('img[alt="RistoApp"]').attributes('src')).toContain('logo-on-dark.svg')
    expect(wrapper.text()).toContain('Alto padrão de mercado')
    expect(wrapper.get('blockquote').classes()).toContain('font-display')
  })
})
