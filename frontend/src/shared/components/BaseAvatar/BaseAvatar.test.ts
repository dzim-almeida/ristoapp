import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'

import BaseAvatar from './BaseAvatar.vue'
import { getInitials } from './initials'

describe('getInitials', () => {
  it.each([
    ['Carlos André', 'CA'],
    ['Maria da Silva', 'MS'],
    ['Carlos', 'C'],
    ['  ', ''],
    ['Ágata Luz', 'ÁL'],
  ])('turns %j into %j', (name, initials) => {
    // UI-03 case 01
    expect(getInitials(name)).toBe(initials)
  })

  it('handles a missing name', () => {
    expect(getInitials(undefined)).toBe('')
  })
})

describe('BaseAvatar', () => {
  it('shows the icon without a name and is hidden from screen readers', () => {
    // UI-03 case 02
    const wrapper = mount(BaseAvatar)

    expect(wrapper.attributes('aria-hidden')).toBe('true')
    expect(wrapper.find('svg').exists()).toBe(true)
    expect(wrapper.text()).toBe('')
  })

  it('shows the initials of the name', () => {
    const wrapper = mount(BaseAvatar, { props: { name: 'Carlos André' } })

    expect(wrapper.text()).toBe('CA')
    expect(wrapper.find('svg').exists()).toBe(false)
  })

  it('shows the icon when a name has no initials', () => {
    const wrapper = mount(BaseAvatar, { props: { name: '   ' } })

    expect(wrapper.find('svg').exists()).toBe(true)
  })

  it('uses the brand tone and ring of the header avatar', () => {
    const wrapper = mount(BaseAvatar, { props: { size: 'sm', tone: 'brand', ring: true } })

    expect(wrapper.classes()).toEqual(expect.arrayContaining(['size-8', 'bg-primary', 'ring-primary-ring']))
  })
})
