import { flushPromises, mount } from '@vue/test-utils'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { h } from 'vue'

import { BaseDecimalInput, BaseTooltipProvider } from '@/shared/components'

import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'

import { ApiError } from '@/shared/api/errors'

import { cookItem, executionItem, PENDING_ITEM, SEMI_ITEM } from '../test-support/fixtures'
import { stockCountService } from '../service'
import type { ExecutionItem } from '../types'
import MeasureItemCard from './MeasureItemCard.vue'

const EXECUTION_ID = 'b5c6d7e8-f9a0-4b1c-8d2e-3f4a5b6c7d8e'

function mountCard(item: ExecutionItem, editable = true) {
  return mount({ render: () => h(BaseTooltipProvider, () => h(MeasureItemCard, { executionId: EXECUTION_ID, item, editable })) })
}

function mountWithQuery(item: ExecutionItem, editable = true) {
  return mount(
    { render: () => h(BaseTooltipProvider, () => h(MeasureItemCard, { executionId: EXECUTION_ID, item, editable })) },
    { global: { plugins: [[VueQueryPlugin, { queryClient: new QueryClient({ defaultOptions: { queries: { retry: false } } }) }]] } },
  )
}

afterEach(() => {
  vi.useRealTimers()
  vi.restoreAllMocks()
})

describe('MeasureItemCard', () => {
  it('shows no expected balance nor other counts for an item of the cook', () => {
    // Stock-Count 57 · case 18
    const wrapper = mountCard(cookItem())
    expect(wrapper.find('[data-part="expected"]').exists()).toBe(false)
    expect(wrapper.text()).not.toContain('Estoque atual')
    expect(wrapper.text()).toContain('Cerveja Long Neck 355 ml')
  })

  it('shows the expected balance in the open count only', () => {
    // Stock-Count 10 · case 17
    expect(mountCard(executionItem()).find('[data-part="expected"]').exists()).toBe(false)
    expect(mountCard({ ...executionItem(), expected: '48.000' }).get('[data-part="expected"]').text()).toBe('Estoque atual: 48 un')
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

  it('"Não há etiquetas" saves no part; a moved item offers "Medir de novo" with restart', async () => {
    // Stock-Count 19 · case 10
    const semi = { ...SEMI_ITEM, status: 'pending' as const, labels_read: 0, version: 1 }
    const save = vi
      .spyOn(stockCountService, 'saveMeasurements')
      .mockResolvedValueOnce({ ...semi, status: 'counted', version: 2 })
      .mockRejectedValueOnce(new ApiError(409, 'ITEM_MOVED_WHILE_MEASURING', 'x'))
      .mockResolvedValueOnce({ ...semi, version: 3 })
    const wrapper = mountWithQuery(semi)
    await flushPromises()
    expect(wrapper.text()).toContain('Nenhuma etiqueta lida')
    expect(wrapper.text()).toContain('Quantidade sem etiqueta')
    expect(wrapper.text()).toContain('semi-preparado')
    expect(wrapper.findAll('button').some((node) => node.text() === 'Adicionar medição')).toBe(false)

    await wrapper.findAll('button').find((node) => node.text() === 'Não há etiquetas')!.trigger('click')
    await flushPromises()
    expect(save).toHaveBeenLastCalledWith(EXECUTION_ID, semi.id, { version: 1, measurements: [] })

    vi.useFakeTimers()
    wrapper.findAllComponents(BaseDecimalInput)[0]!.vm.$emit('update:modelValue', '0.5')
    await vi.advanceTimersByTimeAsync(600)
    expect(wrapper.get('[data-part="moved"]').text()).toContain('As medições deste insumo serão apagadas e ele volta a pendente.')
    await wrapper.findAll('button').find((node) => node.text() === 'Medir de novo')!.trigger('click')
    await vi.advanceTimersByTimeAsync(0)
    expect(save).toHaveBeenLastCalledWith(EXECUTION_ID, semi.id, { version: 2, measurements: [], restart: true })
    expect(wrapper.find('[data-part="moved"]').exists()).toBe(false)
  })

  it('shows a semi-prepared item counted by its labels as counted, with the labels as its total', async () => {
    // Verification 2026-12-04, F1: the API counts it by the labels, with no total of parts
    vi.spyOn(stockCountService, 'listItemLabels').mockResolvedValue([])
    const card = (item: ExecutionItem) => mountWithQuery(item)
    const read = card({ ...SEMI_ITEM, labels_read: 4, pots_weighed: 1 })
    await flushPromises()
    expect(read.get('[data-part="item-badge"]').text()).toBe('Contado')
    expect(read.get('[data-part="total"]').text()).toBe('4 etiquetas · 1 pote')

    const none = card({ ...SEMI_ITEM, labels_read: 0 })
    await flushPromises()
    expect(none.get('[data-part="item-badge"]').text()).toBe('Contado')
    expect(none.get('[data-part="total"]').text()).toBe('Sem etiquetas')

    const one = card({ ...SEMI_ITEM, labels_read: 1 })
    await flushPromises()
    expect(one.get('[data-part="total"]').text()).toBe('1 etiqueta')

    const pending = card({ ...SEMI_ITEM, status: 'pending', labels_read: 0 })
    await flushPromises()
    expect(pending.get('[data-part="item-badge"]').text()).toBe('Pendente')
    expect(pending.get('[data-part="total"]').text()).toBe('—')
  })

  it('shows no balance of a semi-prepared item in the open count', async () => {
    // Stock-Count 19 · case 18
    const wrapper = mountWithQuery({ ...SEMI_ITEM, labels_read: 0, expected: '2.000' } as ExecutionItem)
    vi.spyOn(stockCountService, 'listItemLabels').mockResolvedValue([])
    await flushPromises()
    expect(wrapper.find('[data-part="expected"]').exists()).toBe(false)
  })
})
