import { flushPromises, mount } from '@vue/test-utils'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { defineComponent, h } from 'vue'

import LabelTestCard from '../components/LabelTestCard.vue'
import { LAST_PRINT_TEST_KEY } from '../constants'
import { useLastPrintTest } from './useLastPrintTest'

const print = vi.fn<(labels: unknown[]) => Promise<void>>().mockResolvedValue()
vi.mock('@/shared/composables/useLabelPrint', () => ({
  useLabelPrint: () => ({ print, printing: { value: false } }),
}))

const NOW = new Date(2026, 11, 2, 9, 5)

function mountCard() {
  return mount(
    defineComponent(() => {
      const test = useLastPrintTest(() => 'La Piazza', () => NOW)
      return () => h(LabelTestCard, { lastTest: test.lastTest.value, printing: false, now: NOW, onPrint: test.printTest })
    }),
  )
}

beforeEach(() => {
  localStorage.clear()
  print.mockClear()
})

afterEach(() => {
  vi.restoreAllMocks()
})

describe('test print', () => {
  it('prints the sample label and records the time when the window opens', async () => {
    // Settings 05 case 2
    const wrapper = mountCard()
    expect(wrapper.get('[data-part="last-test"]').text()).toBe('Nenhum teste neste aparelho')

    await wrapper.get('button').trigger('click')
    await flushPromises()

    expect(print).toHaveBeenCalledOnce()
    expect(print.mock.calls[0]![0]).toEqual([expect.objectContaining({ title: 'Etiqueta de teste', lotLine: 'La Piazza' })])
    expect(localStorage.getItem(LAST_PRINT_TEST_KEY)).toBe(NOW.toISOString())
    expect(wrapper.get('[data-part="last-test"]').text()).toBe('Último teste: hoje, 09:05')
  })

  it('works without storage: no badge of a past test, and the print still opens', async () => {
    // Settings 05 case 3
    vi.spyOn(Storage.prototype, 'getItem').mockImplementation(() => {
      throw new Error('SecurityError')
    })
    vi.spyOn(Storage.prototype, 'setItem').mockImplementation(() => {
      throw new Error('SecurityError')
    })
    const wrapper = mountCard()

    expect(wrapper.get('[data-part="last-test"]').text()).toBe('Nenhum teste neste aparelho')
    await wrapper.get('button').trigger('click')
    await flushPromises()

    expect(print).toHaveBeenCalledOnce()
  })
})
