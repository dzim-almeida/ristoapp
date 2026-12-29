import { mount, type VueWrapper } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeEach, describe, expect, it } from 'vitest'

import ItemAlerts from './ItemAlerts.vue'

let wrapper: VueWrapper | undefined

beforeEach(() => {
  setActivePinia(createPinia())
})

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
  document.body.innerHTML = ''
})

describe('ItemAlerts', () => {
  it('shows the seals of the row', () => {
    // Stock-Count 11 · case 15, Stock-Count 19 §9.5: the moved seals left with the acceptance
    expect(
      mount(ItemAlerts, {
        props: {
          alerts: [
            { tone: 'danger', text: 'Sobra acima da tolerância' },
            { tone: 'amber', text: 'Sem custo' },
          ],
        },
      }).text(),
    ).toBe('Sobra acima da tolerânciaSem custo')
    expect(mount(ItemAlerts, { props: { alerts: [] } }).text()).toBe('')
  })
})
