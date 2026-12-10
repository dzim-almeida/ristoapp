import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeEach, describe, expect, it } from 'vitest'
import { h } from 'vue'

import { BaseTooltipProvider } from '@/shared/components'

import { RESULT_ITEMS } from '../test-support/fixtures'
import ResultItemMenu from './ResultItemMenu.vue'

let wrapper: VueWrapper | undefined

beforeEach(() => {
  setActivePinia(createPinia())
})

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
  document.body.innerHTML = ''
})

describe('ResultItemMenu', () => {
  it('offers the previous rounds only for an item already recounted', async () => {
    // Stock-Count 11 · case 16
    const items = async (recountCount: number) => {
      wrapper = mount(
        { render: () => h(BaseTooltipProvider, () => h(ResultItemMenu, { item: { ...RESULT_ITEMS[0]!, recount_count: recountCount } })) },
        { attachTo: document.body },
      )
      await wrapper.get('button').trigger('keydown', { key: 'Enter' })
      await flushPromises()
      const texts = [...document.querySelectorAll('[role="menuitem"]')].map((item) => item.textContent?.trim())
      wrapper.unmount()
      document.body.innerHTML = ''
      return texts
    }
    expect(await items(1)).toEqual(['Marcar para recontagem', 'Ver rodadas anteriores', 'Excluir item'])
    expect(await items(0)).toEqual(['Marcar para recontagem', 'Excluir item'])
    wrapper = undefined
  })
})
