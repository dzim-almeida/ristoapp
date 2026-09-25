import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'

import PasswordStrengthMeter from './PasswordStrengthMeter.vue'

const filledBars = (wrapper: ReturnType<typeof mount>) =>
  wrapper.findAll('[data-part="bar"][data-filled="true"]').length

describe('PasswordStrengthMeter', () => {
  it('shows 3 filled bars and "Forte" for a level 3 password', () => {
    // case 42
    const wrapper = mount(PasswordStrengthMeter, { props: { password: 'Mesaazul42' } })

    expect(filledBars(wrapper)).toBe(3)
    expect(wrapper.get('[aria-live="polite"]').text()).toBe('Força da senha: Forte')
    expect(wrapper.get('[data-part="bars"]').attributes('aria-hidden')).toBe('true')
  })

  it('keeps the same live text while the level does not change', async () => {
    // case 43
    const wrapper = mount(PasswordStrengthMeter, { props: { password: 'abc' } })
    const region = wrapper.get('[aria-live="polite"]')

    // Three more characters, all still level 1 (under 8 characters)
    for (const password of ['abcd', 'abcde', 'abcdef']) {
      await wrapper.setProps({ password })
      expect(region.text()).toBe('Força da senha: Fraca')
    }
  })

  it('has an empty live region and no filled bar without a password', () => {
    const wrapper = mount(PasswordStrengthMeter, { props: { password: '' } })

    expect(filledBars(wrapper)).toBe(0)
    expect(wrapper.get('[aria-live="polite"]').text()).toBe('')
  })

  it('rates a password with personal data as weak', () => {
    const wrapper = mount(PasswordStrengthMeter, {
      props: { password: 'Carlos-2026-!', context: ['Carlos'] },
    })

    expect(filledBars(wrapper)).toBe(1)
    expect(wrapper.text()).toContain('Fraca')
  })
})
