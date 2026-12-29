import { mount, type VueWrapper } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeEach, describe, expect, it } from 'vitest'

import SignedValue from './SignedValue.vue'

let wrapper: VueWrapper | undefined

beforeEach(() => {
  setActivePinia(createPinia())
})

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
  document.body.innerHTML = ''
})

describe('SignedValue', () => {
  it('writes shortage, surplus, zero and no cost, without an arrow', () => {
    // Stock-Count 11 · case 09
    const shortage = mount(SignedValue, { props: { value: '-87.50', kind: 'money' } })
    expect(shortage.text()).toBe('−R$ 87,50')
    expect(shortage.classes()).toContain('text-danger-text')
    const surplus = mount(SignedValue, { props: { value: '3.000', kind: 'quantity', unit: 'un' } })
    expect(surplus.text()).toBe('+3 un')
    expect(surplus.classes()).toContain('text-success-text')
    expect(mount(SignedValue, { props: { value: '0.000', kind: 'quantity', unit: 'un' } }).text()).toBe('igual')
    expect(mount(SignedValue, { props: { value: null, kind: 'money', costMissing: true } }).text()).toBe('sem custo')
    expect(shortage.html()).not.toMatch(/arrow/i)
  })
})
