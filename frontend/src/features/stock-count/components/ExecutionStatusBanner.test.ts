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

  it('says the count was finalized, and warns only a stockist with no card (Stock-Count 56 · cases 26 and 27)', () => {
    const SELF = executionInProgress().responsible
    const finalized = mount(ExecutionStatusBanner, { props: { execution: executionInProgress({ status: 'awaiting_validation' }), isResponsible: false, isAdmin: true } })
    expect(finalized.text()).toBe('Contagem finalizada. Aguardando a conferência e a validação do administrador. As medições não podem mais ser alteradas.')

    const noCard = mount(ExecutionStatusBanner, { props: { execution: executionInProgress(), isResponsible: false, isAdmin: false, userId: 'someone-else' } })
    expect(noCard.text()).toContain('Nenhum cartão desta contagem está com você.')
    const withCard = mount(ExecutionStatusBanner, { props: { execution: executionInProgress(), isResponsible: true, isAdmin: false, userId: SELF.id } })
    expect(withCard.find('[data-part="status-banner"]').exists()).toBe(false)
    const admin = mount(ExecutionStatusBanner, { props: { execution: executionInProgress(), isResponsible: false, isAdmin: true, userId: 'someone-else' } })
    expect(admin.find('[data-part="status-banner"]').exists()).toBe(false)
    const measuring = mount(ExecutionStatusBanner, { props: { execution: executionInProgress(), isResponsible: false, isAdmin: false, userId: 'someone-else', measure: true } })
    expect(measuring.find('[data-part="status-banner"]').exists()).toBe(false)
  })
})
