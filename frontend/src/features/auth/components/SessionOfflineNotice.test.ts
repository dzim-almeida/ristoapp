import { mount } from '@vue/test-utils'
import { afterEach, describe, expect, it } from 'vitest'

import SessionOfflineNotice from './SessionOfflineNotice.vue'

const mounted: { unmount: () => void }[] = []

afterEach(() => {
  mounted.splice(0).forEach((wrapper) => wrapper.unmount())
})

function mountNotice(retrying = false) {
  const wrapper = mount(SessionOfflineNotice, { props: { retrying } })
  mounted.push(wrapper)
  return wrapper
}

describe('SessionOfflineNotice', () => {
  it('explains that the session is still saved', () => {
    const wrapper = mountNotice()

    expect(wrapper.get('[data-part="title"]').text()).toBe('Sem conexão com o servidor')
    expect(wrapper.text()).toContain('Verifique sua internet. Sua sessão continua salva neste dispositivo.')
  })

  it('emits retry on "Tentar novamente"', async () => {
    // case 23
    const wrapper = mountNotice()

    await wrapper.get('button').trigger('click')

    expect(wrapper.emitted('retry')).toHaveLength(1)
  })

  it('emits retry by itself when the browser is back online', () => {
    // case 24
    const wrapper = mountNotice()

    window.dispatchEvent(new Event('online'))

    expect(wrapper.emitted('retry')).toHaveLength(1)
  })

  it('shows the button loading while retrying, and ignores clicks', async () => {
    const wrapper = mountNotice(true)

    await wrapper.get('button').trigger('click')

    expect(wrapper.get('button').attributes('aria-busy')).toBe('true')
    expect(wrapper.emitted('retry')).toBeUndefined()
  })

  it('stops listening to the network once removed', () => {
    const wrapper = mountNotice()
    mounted.pop()?.unmount()

    window.dispatchEvent(new Event('online'))

    expect(wrapper.emitted('retry')).toBeUndefined()
  })
})
