import { flushPromises, mount } from '@vue/test-utils'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { h } from 'vue'

import { BaseDecimalInput, BaseTooltipProvider } from '@/shared/components'

import { executionItem, PENDING_ITEM } from '../fixtures'
import type { ExecutionItem } from '../types'
import MeasureItemCard from './MeasureItemCard.vue'

const EXECUTION_ID = 'b5c6d7e8-f9a0-4b1c-8d2e-3f4a5b6c7d8e'

function mountCard(item: ExecutionItem, editable = true) {
  return mount({ render: () => h(BaseTooltipProvider, () => h(MeasureItemCard, { executionId: EXECUTION_ID, item, editable })) })
}

afterEach(() => {
  vi.useRealTimers()
})

describe('MeasureItemCard', () => {
  it('shows the expected balance in the open count only', () => {
    // Stock-Count 10 · case 17
    expect(mountCard(executionItem()).find('[data-part="expected"]').exists()).toBe(false)
    expect(mountCard({ ...executionItem(), expected: '48.000' }).get('[data-part="expected"]').text()).toBe('Saldo esperado: 48 un')
  })

  it('shows the four badges', () => {
    // Stock-Count 10 · case 18
    const badge = (item: ExecutionItem) => mountCard(item).get('[data-part="item-badge"]').text()
    expect(badge(executionItem())).toBe('Contado')
    expect(badge(PENDING_ITEM)).toBe('Pendente')
    const zero = mountCard(executionItem({ total: '0.000' }))
    expect(zero.get('[data-part="item-badge"]').text()).toBe('Zero informado')
    expect(zero.get('[data-part="zero-hint"]').text()).toBe('Zero é uma medição válida.')
    expect(badge(executionItem({ status: 'excluded', total: null }))).toBe('Excluído')
  })

  it('shows an excluded item read only, with the reason and who excluded it', () => {
    // Stock-Count 10 · case 19
    const wrapper = mountCard(
      executionItem({ status: 'excluded', excluded: { reason: 'Garrafa quebrada, item descontinuado.', by: 'Carlos André', at: '2026-11-24T11:00:00Z' } }),
    )
    expect(wrapper.get('[data-part="excluded"]').text()).toBe('Excluído por Carlos André: "Garrafa quebrada, item descontinuado."')
    expect(wrapper.findComponent(BaseDecimalInput).exists()).toBe(false)
  })

  it('disables the fields of someone who is not the responsible', () => {
    // Stock-Count 10 · case 20
    const wrapper = mountCard(executionItem(), false)
    expect(wrapper.findAllComponents(BaseDecimalInput).every((input) => input.props('disabled'))).toBe(true)
    expect(wrapper.text()).not.toContain('Adicionar medição')
  })

  it('shows the total of the client while editing', async () => {
    vi.useFakeTimers()
    const wrapper = mountCard(executionItem())
    expect(wrapper.get('[data-part="total"]').text()).toBe('41 un')

    wrapper.findAllComponents(BaseDecimalInput)[1]!.vm.$emit('update:modelValue', '7')
    await flushPromises()
    expect(wrapper.get('[data-part="total"]').text()).toBe('43 un')
  })
})
