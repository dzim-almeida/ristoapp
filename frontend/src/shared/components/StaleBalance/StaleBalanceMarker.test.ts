import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { afterEach, describe, expect, it } from 'vitest'
import { h } from 'vue'

import BaseTooltipProvider from '../BaseTooltip/BaseTooltipProvider.vue'
import type { StaleBalanceState } from './stale-balance'
import StaleBalanceMarker from './StaleBalanceMarker.vue'

let wrapper: VueWrapper | undefined

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
  document.body.innerHTML = ''
})

const LATE: StaleBalanceState = { postedUntil: '2026-11-09', daysBehind: 9, overdue: true }
const OK: StaleBalanceState = { postedUntil: '2026-11-17', daysBehind: 1, overdue: false }
const NEVER: StaleBalanceState = { postedUntil: null, daysBehind: null, overdue: false }

function mountMarker(state: StaleBalanceState) {
  wrapper = mount({ render: () => h(BaseTooltipProvider, { delayDuration: 0 }, () => h(StaleBalanceMarker, { state })) }, { attachTo: document.body })
  return wrapper.get('[data-part="stale-marker"]')
}

describe('StaleBalanceMarker', () => {
  it('colors the clock by the tone and names it with the text', () => {
    // UI 14 · case 06
    expect(mountMarker(LATE).classes()).toContain('text-amber')
    expect(mountMarker(LATE).attributes('aria-label')).toBe('Vendas lançadas até 09/11 · há 9 dias')
    wrapper!.unmount()
    expect(mountMarker(OK).classes()).toContain('text-text-muted')
    wrapper!.unmount()
    const never = mountMarker(NEVER)
    expect(never.classes()).toContain('text-amber')
    expect(never.attributes('aria-label')).toBe('Nenhuma venda lançada ainda')
  })

  it('opens the tooltip on focus and can be reached by keyboard', async () => {
    // UI 14 · cases 07 and 08
    const marker = mountMarker(LATE)
    expect(marker.attributes('tabindex')).toBe('0')
    await marker.trigger('focus')
    await flushPromises()
    expect(document.body.textContent).toContain('Vendas lançadas até 09/11 · há 9 dias')
    expect(document.querySelector('[role="tooltip"]')?.textContent).toContain('Vendas lançadas até 09/11 · há 9 dias')
  })
})
