import { flushPromises, mount } from '@vue/test-utils'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import BaseCopyButton from './BaseCopyButton.vue'

const originalClipboard = Object.getOwnPropertyDescriptor(navigator, 'clipboard')

function stubClipboard(writeText: ((text: string) => Promise<void>) | undefined): void {
  Object.defineProperty(navigator, 'clipboard', {
    configurable: true,
    value: writeText ? { writeText } : undefined,
  })
}

beforeEach(() => {
  vi.useFakeTimers()
})

afterEach(() => {
  vi.useRealTimers()
  if (originalClipboard) Object.defineProperty(navigator, 'clipboard', originalClipboard)
  else Reflect.deleteProperty(navigator, 'clipboard')
})

function mountButton() {
  return mount(BaseCopyButton, { props: { value: 'K7QM-9XRT-4HWZ', label: 'Copiar Senha' } })
}

describe('BaseCopyButton', () => {
  it('copies, confirms for 2 seconds and announces it', async () => {
    // case 25
    const writeText = vi.fn(() => Promise.resolve())
    stubClipboard(writeText)
    const wrapper = mountButton()

    await wrapper.find('button').trigger('click')
    await flushPromises()

    expect(writeText).toHaveBeenCalledWith('K7QM-9XRT-4HWZ')
    expect(wrapper.find('button').text()).toBe('Copiado!')
    expect(wrapper.find('[aria-live="polite"]').text()).toBe('Copiado')
    expect(wrapper.emitted('copied')).toHaveLength(1)

    vi.advanceTimersByTime(2000)
    await flushPromises()
    expect(wrapper.find('button').text()).toBe('Copiar Senha')
  })

  it('says so when the clipboard refuses, and never fakes success', async () => {
    // case 26
    stubClipboard(() => Promise.reject(new Error('denied')))
    const wrapper = mountButton()

    await wrapper.find('button').trigger('click')
    await flushPromises()

    expect(wrapper.find('button').text()).toBe('Não foi possível copiar')
    expect(wrapper.emitted('error')).toHaveLength(1)
    expect(wrapper.emitted('copied')).toBeUndefined()
    expect(wrapper.text()).not.toContain('Copiado!')
  })

  it('fails the same way without the Clipboard API', async () => {
    // case 27
    stubClipboard(undefined)
    const wrapper = mountButton()

    await wrapper.find('button').trigger('click')
    await flushPromises()

    expect(wrapper.find('button').text()).toBe('Não foi possível copiar')
    expect(wrapper.emitted('error')).toHaveLength(1)

    vi.advanceTimersByTime(3000)
    await flushPromises()
    expect(wrapper.find('button').text()).toBe('Copiar Senha')
  })
})
