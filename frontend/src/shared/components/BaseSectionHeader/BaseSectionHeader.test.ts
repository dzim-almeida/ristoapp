import { mount } from '@vue/test-utils'
import { User } from '@lucide/vue'
import { describe, expect, it } from 'vitest'

import BaseSectionHeader from './BaseSectionHeader.vue'

describe('BaseSectionHeader', () => {
  it('renders the title with the requested heading level', () => {
    // case 24
    const wrapper = mount(BaseSectionHeader, { props: { title: 'Dados do responsável', as: 'h3' } })

    expect(wrapper.get('h3').text()).toBe('Dados do responsável')
    expect(wrapper.find('h2').exists()).toBe(false)
  })

  it('defaults to h2 and renders description, icon tile and aside', () => {
    const wrapper = mount(BaseSectionHeader, {
      props: {
        title: 'Dados da empresa',
        description: 'Identificação jurídica e comercial da operação',
        icon: User,
      },
      slots: { aside: '<span class="aside">Fiscal</span>' },
    })

    expect(wrapper.get('h2').text()).toBe('Dados da empresa')
    expect(wrapper.text()).toContain('Identificação jurídica e comercial da operação')
    expect(wrapper.get('[aria-hidden="true"]').find('svg').exists()).toBe(true)
    expect(wrapper.get('.aside').text()).toBe('Fiscal')
    expect(wrapper.classes()).toContain('border-b')
  })
})
