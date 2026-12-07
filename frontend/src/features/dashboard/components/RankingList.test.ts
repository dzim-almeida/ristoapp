import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'

import { SALES_MENU_READY } from '../fixtures'

import RankingList from './RankingList.vue'

describe('RankingList', () => {
  it('shows each quantity as text without the trailing zeros, and the first bar full', () => {
    // Dashboard 10 §9, case 2
    const wrapper = mount(RankingList, { props: { rows: SALES_MENU_READY.performance!.top } })

    expect(wrapper.text()).toContain('96 un.')
    expect(wrapper.text()).toContain('72,5 un.')
    expect(wrapper.findAll('div[style]')[0].attributes('style')).toContain('width: 100%')
  })
})
