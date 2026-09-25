import { mount } from '@vue/test-utils'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import SessionSplash from './SessionSplash.vue'

beforeEach(() => {
  vi.useFakeTimers()
})

afterEach(() => {
  vi.useRealTimers()
})

describe('SessionSplash', () => {
  it('never shows up when the session check ends within 100 ms', async () => {
    // case 21
    const wrapper = mount(SessionSplash)

    await vi.advanceTimersByTimeAsync(100)
    expect(wrapper.find('[role="status"]').exists()).toBe(false)

    wrapper.unmount() // refresh answered: App.vue swaps the splash for the route
    expect(vi.getTimerCount()).toBe(0)
  })

  it('shows the logo and the spinner after 150 ms on a slow check', async () => {
    // case 22
    const wrapper = mount(SessionSplash)

    await vi.advanceTimersByTimeAsync(149)
    expect(wrapper.find('[role="status"]').exists()).toBe(false)

    await vi.advanceTimersByTimeAsync(1)
    expect(wrapper.get('[role="status"]').text()).toBe('Verificando sua sessão')
    expect(wrapper.find('img').exists()).toBe(true)
  })
})
