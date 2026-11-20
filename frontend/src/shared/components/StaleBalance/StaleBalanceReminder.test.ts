import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'

import StaleBalanceReminder from './StaleBalanceReminder.vue'

const withAction = { actions: '<button type="button">Lançar vendas</button>' }

describe('StaleBalanceReminder', () => {
  it('warns a late posting and the lack of one, with the action', () => {
    // UI 14 · case 11
    const late = mount(StaleBalanceReminder, { props: { state: { postedUntil: '2026-11-09', daysBehind: 9, overdue: true } }, slots: withAction })
    expect(late.classes()).toContain('bg-amber-soft')
    expect(late.get('[data-part="title"]').text()).toBe('Última venda lançada há 9 dias')
    expect(late.text()).toContain('As vendas estão lançadas até 09/11/2026. Até lá, o saldo do estoque pode estar desatualizado.')
    expect(late.get('[data-part="actions"]').text()).toBe('Lançar vendas')

    const never = mount(StaleBalanceReminder, { props: { state: { postedUntil: null, daysBehind: null, overdue: false } }, slots: withAction })
    expect(never.get('[data-part="title"]').text()).toBe('Nenhuma venda lançada ainda')
    expect(never.text()).toContain('O saldo do estoque não considera as vendas. Lance o primeiro período para começar.')
  })

  it('renders nothing in time', () => {
    // UI 14 · case 12
    const ok = mount(StaleBalanceReminder, { props: { state: { postedUntil: '2026-11-17', daysBehind: 1, overdue: false } }, slots: withAction })
    expect(ok.find('[data-part="stale-reminder"]').exists()).toBe(false)
    expect(ok.text()).toBe('')
  })
})
