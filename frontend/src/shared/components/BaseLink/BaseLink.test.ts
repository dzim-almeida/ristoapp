import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'
import { createMemoryHistory, createRouter, RouterLink } from 'vue-router'

import BaseLink from './BaseLink.vue'

const router = createRouter({
  history: createMemoryHistory(),
  routes: [{ path: '/', component: { template: '<div />' } }, { path: '/cadastro', component: { template: '<div />' } }],
})

describe('BaseLink', () => {
  it('renders a RouterLink for internal routes', () => {
    // case 20
    const wrapper = mount(BaseLink, {
      props: { to: '/cadastro' },
      slots: { default: 'Cadastre seu restaurante' },
      global: { plugins: [router] },
    })

    expect(wrapper.findComponent(RouterLink).exists()).toBe(true)
    expect(wrapper.get('a').attributes('href')).toBe('/cadastro')
    expect(wrapper.get('a').attributes('target')).toBeUndefined()
  })

  it('opens external addresses in a new tab, safely and announced', () => {
    // case 21
    const wrapper = mount(BaseLink, {
      props: { href: 'https://suporte.exemplo.com' },
      slots: { default: 'Fale com o suporte' },
    })

    const link = wrapper.get('a')
    expect(link.attributes()).toMatchObject({
      href: 'https://suporte.exemplo.com',
      target: '_blank',
      rel: 'noopener noreferrer',
    })
    expect(link.get('.sr-only').text()).toBe('(abre em nova aba)')
  })

  it('keeps same-origin addresses in the same tab', () => {
    const wrapper = mount(BaseLink, { props: { href: '/termos' }, slots: { default: 'Termos' } })

    expect(wrapper.get('a').attributes('target')).toBeUndefined()
    expect(wrapper.find('.sr-only').exists()).toBe(false)
  })

  it('always underlines inline links', () => {
    const wrapper = mount(BaseLink, {
      props: { href: '/termos', variant: 'inline' },
      slots: { default: 'Termos de uso' },
    })

    expect(wrapper.get('a').classes()).toContain('underline')
  })

  it('has the subtle look: muted, underlined only on hover', () => {
    // UI-03 case 11
    const wrapper = mount(BaseLink, {
      props: { href: '/termos', variant: 'subtle' },
      slots: { default: 'Termos' },
    })

    const classes = wrapper.get('a').classes()
    expect(classes).toEqual(expect.arrayContaining(['text-text-muted', 'hover:text-text', 'hover:underline']))
    expect(classes).not.toContain('underline')
  })

  it('has a 12 px size for the footer', () => {
    // UI-03 revision 3: the footer links are 12 px in the Figma
    const wrapper = mount(BaseLink, {
      props: { href: '/termos', size: 'xs' },
      slots: { default: 'Termos' },
    })

    expect(wrapper.get('a').classes()).toContain('text-xs')
  })
})
