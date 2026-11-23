import { describe, expect, it } from 'vitest'

import { describeStaleBalance, needsReminder } from './stale-balance'

describe('describeStaleBalance', () => {
  it('writes a late posting', () => {
    // UI 14 · case 01
    expect(describeStaleBalance({ postedUntil: '2026-11-09', daysBehind: 9, overdue: true })).toEqual({
      tone: 'late',
      short: 'Vendas lançadas até 09/11 · há 9 dias',
      title: 'Última venda lançada há 9 dias',
      body: 'As vendas estão lançadas até 09/11/2026. Até lá, o saldo do estoque pode estar desatualizado.',
    })
  })

  it('writes a posting in time, yesterday and today', () => {
    // UI 14 · cases 02 and 03
    const yesterday = describeStaleBalance({ postedUntil: '2026-11-17', daysBehind: 1, overdue: false })
    expect(yesterday.short).toBe('Vendas lançadas até 17/11 · ontem')
    expect(yesterday.tone).toBe('ok')
    expect(describeStaleBalance({ postedUntil: '2026-11-18', daysBehind: 0, overdue: false }).title).toBe('Última venda lançada hoje')
  })

  it('writes the lack of any posting', () => {
    // UI 14 · case 04
    const never = describeStaleBalance({ postedUntil: null, daysBehind: null, overdue: false })
    expect(never.tone).toBe('late')
    expect([never.short, never.title]).toEqual(['Nenhuma venda lançada ainda', 'Nenhuma venda lançada ainda'])
    expect(never.body).toBe('O saldo do estoque não considera as vendas. Lance o primeiro período para começar.')
  })

  it('reads the day as text, without a time zone shift', () => {
    // UI 14 · case 05: a Date of "2026-11-09" would be 08/11 west of UTC
    expect(describeStaleBalance({ postedUntil: '2026-11-09', daysBehind: 9, overdue: true }).short).toContain('09/11')
    expect(needsReminder({ postedUntil: '2026-11-17', daysBehind: 1, overdue: false })).toBe(false)
  })
})
