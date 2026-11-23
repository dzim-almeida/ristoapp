import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'

import StaleBalanceCaption from './StaleBalanceCaption.vue'

describe('StaleBalanceCaption', () => {
  it('writes a late posting in amber medium', () => {
    // UI 14 · case 09
    const caption = mount(StaleBalanceCaption, { props: { state: { postedUntil: '2026-11-09', daysBehind: 9, overdue: true } } })
    expect(caption.text()).toBe('Vendas lançadas até 09/11 · há 9 dias')
    expect(caption.classes()).toEqual(expect.arrayContaining(['text-amber', 'font-medium']))
  })

  it('writes a posting in time in gray, and the lack of one in amber', () => {
    // UI 14 · case 10
    const ok = mount(StaleBalanceCaption, { props: { state: { postedUntil: '2026-11-17', daysBehind: 1, overdue: false } } })
    expect(ok.classes()).toContain('text-text-muted')
    expect(ok.classes()).not.toContain('font-medium')
    const never = mount(StaleBalanceCaption, { props: { state: { postedUntil: null, daysBehind: null, overdue: false } } })
    expect(never.classes()).toContain('text-amber')
    expect(never.text()).toBe('Nenhuma venda lançada ainda')
  })
})
