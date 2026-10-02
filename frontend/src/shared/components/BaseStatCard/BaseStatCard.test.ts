import { mount } from '@vue/test-utils'
import { Users } from '@lucide/vue'
import { describe, expect, it } from 'vitest'

import BaseStatCard from './BaseStatCard.vue'

describe('BaseStatCard', () => {
  it('pairs the label and the value, formatted in pt-BR', () => {
    // case 23
    const wrapper = mount(BaseStatCard, { props: { label: 'Total de Colaboradores', value: 1234, icon: Users } })

    expect(wrapper.find('dt').text()).toBe('Total de Colaboradores')
    expect(wrapper.find('dd').text()).toBe('1.234')
  })

  it('shows a skeleton in place of the value while loading', () => {
    // case 24
    const wrapper = mount(BaseStatCard, { props: { label: 'Cozinheiros', value: 3, icon: Users, loading: true } })

    expect(wrapper.find('dd [aria-hidden="true"].animate-pulse').exists()).toBe(true)
    expect(wrapper.find('dd').text()).toBe('')
  })
})
