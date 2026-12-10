import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'

import { executionInProgress } from '../test-support/fixtures'
import ExecutionStatusBanner from './ExecutionStatusBanner.vue'

describe('ExecutionStatusBanner', () => {
  it('says a reversed count is reversed, not only completed', () => {
    // F15 (2026-12-04): on the phone the measurement of a reversed count said "Contagem concluída"
    const reversed = mount(ExecutionStatusBanner, {
      props: { execution: executionInProgress({ status: 'completed', reversed_at: '2026-12-04T18:41:00Z' }), isResponsible: true, isAdmin: true },
    })
    expect(reversed.text()).toBe('Contagem estornada. O estoque voltou ao que era antes da validação. As medições não podem mais ser alteradas.')

    const completed = mount(ExecutionStatusBanner, {
      props: { execution: executionInProgress({ status: 'completed', reversed_at: null }), isResponsible: true, isAdmin: true },
    })
    expect(completed.text()).toBe('Contagem concluída. As medições não podem mais ser alteradas.')
  })
})
