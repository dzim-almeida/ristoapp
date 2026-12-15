import { mount, type VueWrapper } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeEach, describe, expect, it } from 'vitest'

import { executionInProgress } from '../test-support/fixtures'
import ReviewHeaderCards from './ReviewHeaderCards.vue'

let wrapper: VueWrapper | undefined

beforeEach(() => {
  setActivePinia(createPinia())
})

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
  document.body.innerHTML = ''
})

describe('ReviewHeaderCards', () => {
  it('tells the stockist that the composition comes with the validation', () => {
    // F10 (2026-12-04): the stockist has no pendings; before the validation there is no composition
    const cards = mount(ReviewHeaderCards, { props: { execution: executionInProgress({ status: 'awaiting_validation', completeness: null }) } })
    expect(cards.get('[data-part="completeness"]').text()).toBe('Definida na validação')

    const validated = mount(ReviewHeaderCards, { props: { execution: executionInProgress({ status: 'completed', completeness: 'complete' }), labels: 4 } })
    expect(validated.get('[data-part="completeness"]').text()).toBe('Completa')
  })
})
