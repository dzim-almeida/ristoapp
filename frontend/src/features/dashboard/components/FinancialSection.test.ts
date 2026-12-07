import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount } from '@vue/test-utils'
import MockAdapter from 'axios-mock-adapter'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { http } from '@/shared/api/client'
import { configureSession } from '@/shared/api/session'

import { CONTEXT_8_CYCLES, FINANCIAL_NO_CYCLE, FINANCIAL_READY } from '../fixtures'

import FinancialSection from './FinancialSection.vue'

function mountSection() {
  const queryClient = new QueryClient({ defaultOptions: { queries: { retryDelay: 0 } } })
  return mount(FinancialSection, { global: { plugins: [[VueQueryPlugin, { queryClient }]] }, attachTo: document.body })
}

describe('FinancialSection', () => {
  let mock: MockAdapter

  beforeEach(() => {
    configureSession({ getAccessToken: () => 'token', refreshSession: () => Promise.reject(new Error('x')), onSessionExpired: () => {} })
    mock = new MockAdapter(http)
    mock.onGet('/dashboard/context').reply(200, { success: true, data: CONTEXT_8_CYCLES })
  })

  afterEach(() => {
    mock.restore()
    vi.restoreAllMocks()
  })

  it('ready: the four cards, the section with its note and the two cards', async () => {
    // Dashboard 08 §12, cases 8 and 19
    mock.onGet('/dashboard/financial').reply(200, { success: true, data: FINANCIAL_READY })
    const wrapper = mountSection()
    await vi.waitFor(() => expect(wrapper.text()).toContain('CMV do período'))

    expect(wrapper.text()).toContain('Estoque no fim')
    expect(wrapper.text()).toContain('Compras recebidas')
    expect(wrapper.text()).toContain('Perdas declaradas')
    expect(wrapper.text()).toContain('Último ciclo · 23/11 a 29/11/2026')
    expect(wrapper.text()).not.toContain('Escolher outro ciclo')
  })

  it('no closed cycle: only the card of frame S2', async () => {
    mock.onGet('/dashboard/financial').reply(200, { success: true, data: FINANCIAL_NO_CYCLE })
    const wrapper = mountSection()
    await vi.waitFor(() => expect(wrapper.text()).toContain('Ainda não há ciclo fechado'))

    expect(wrapper.text()).not.toContain('CMV do período')
    expect(wrapper.text()).not.toContain('VISÃO FINANCEIRA')
  })

  it('an error hides the four cards and shows the error of the section', async () => {
    // Dashboard 08 §12, case 19 (error) — the answer does not match the schema, which is an error of the section
    mock.onGet('/dashboard/financial').reply(200, { success: true, data: { wrong: true } })
    const wrapper = mountSection()
    await vi.waitFor(() => expect(wrapper.text()).toContain('Não foi possível carregar o financeiro do ciclo'))

    expect(wrapper.text()).not.toContain('Estoque no fim')
  })

  it('choosing another cycle for the CMV asks the API with that cycle, and only that card waits', async () => {
    // Dashboard 08 §12, cases 20 and 21
    const chosen = CONTEXT_8_CYCLES.cycles[1].execution_id
    mock.onGet('/dashboard/financial', { params: {} }).reply(200, { success: true, data: FINANCIAL_READY })
    mock.onGet('/dashboard/financial', { params: { cmv_cycle: chosen } }).reply(() => new Promise(() => {}))
    const wrapper = mountSection()
    await vi.waitFor(() => expect(wrapper.text()).toContain('CMV do período'))

    const cmvCard = wrapper.findComponent({ name: 'CmvCycleCard' })
    cmvCard.vm.$emit('select', chosen)
    await flushPromises()

    expect(mock.history.get.some((request) => request.params?.cmv_cycle === chosen)).toBe(true)
    expect(wrapper.text()).toContain('Estoque no fim')
  })
})
