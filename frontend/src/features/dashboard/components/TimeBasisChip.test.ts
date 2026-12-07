import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'

import TimeBasisChip from './TimeBasisChip.vue'

describe('TimeBasisChip', () => {
  it('shows the text it receives', () => {
    // Dashboard 07 §12, case 20
    expect(mount(TimeBasisChip, { props: { text: 'Hoje' } }).text()).toBe('Hoje')
    expect(mount(TimeBasisChip, { props: { text: 'Ficha atual' } }).text()).toBe('Ficha atual')
  })
})
