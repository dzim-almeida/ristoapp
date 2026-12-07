import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { mount } from '@vue/test-utils'
import MockAdapter from 'axios-mock-adapter'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { http } from '@/shared/api/client'
import { configureSession } from '@/shared/api/session'

import { STOCK_EMPTY, STOCK_READY } from '../fixtures'

import StockSection from './StockSection.vue'

function mountSection() {
  const queryClient = new QueryClient({ defaultOptions: { queries: { retryDelay: 0 } } })
  return mount(StockSection, { global: { plugins: [[VueQueryPlugin, { queryClient }]] } })
}

describe('StockSection', () => {
  let mock: MockAdapter

  beforeEach(() => {
    configureSession({ getAccessToken: () => 'token', refreshSession: () => Promise.reject(new Error('x')), onSessionExpired: () => {} })
    mock = new MockAdapter(http)
  })

  afterEach(() => {
    mock.restore()
  })

  it('ready: the three cards with the "Hoje" label, and the note with the position and the last complete count', async () => {
    // Dashboard 09 §10, cases 14 and 15
    mock.onGet('/dashboard/stock').reply(200, { success: true, data: STOCK_READY })
    const wrapper = mountSection()
    await vi.waitFor(() => expect(wrapper.text()).toContain('Valor em estoque'))

    expect(wrapper.text()).toContain('Estoque abaixo do mínimo')
    expect(wrapper.text()).toContain('Riscos de vencimento')
    expect(wrapper.findAll('span').filter((span) => span.text() === 'Hoje')).toHaveLength(3)
    expect(wrapper.text()).toContain('· última contagem completa em 29/11')
  })

  it('empty stock: the empty states of the three cards', async () => {
    mock.onGet('/dashboard/stock').reply(200, { success: true, data: STOCK_EMPTY })
    const wrapper = mountSection()
    await vi.waitFor(() => expect(wrapper.text()).toContain('Nenhum insumo com saldo'))

    expect(wrapper.text()).toContain('Nenhum insumo abaixo do mínimo')
    expect(wrapper.text()).toContain('Nenhum lote em risco')
  })

  it('an error of the route replaces the three cards with one error', async () => {
    mock.onGet('/dashboard/stock').reply(500, { success: false, error: { code: 'INTERNAL', message: 'x', field: null, details: [] } })
    const wrapper = mountSection()
    await vi.waitFor(() => expect(wrapper.text()).toContain('Não foi possível carregar o estoque'))

    expect(wrapper.text()).not.toContain('Riscos de vencimento')
  })
})
