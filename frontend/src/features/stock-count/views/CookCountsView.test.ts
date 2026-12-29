import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { h } from 'vue'
import { createMemoryHistory, createRouter, RouterView, type Router } from 'vue-router'

import { COOK_CARD_ROUTE_NAME, MY_COUNTS_ROUTE_NAME } from '../constants'
import { stockCountService } from '../service'
import { cookCard, cookExecutionEntry, NOW, page } from '../test-support/fixtures'
import { signIn } from '../test-support/test-utils'
import type { CookExecutionListEntry, Paginated } from '../types'
import CookCountsView from './CookCountsView.vue'

let wrapper: VueWrapper | undefined
let router: Router

beforeEach(() => {
  setActivePinia(createPinia())
  vi.useFakeTimers({ toFake: ['Date'] })
  vi.setSystemTime(NOW)
})

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
  document.body.innerHTML = ''
  vi.useRealTimers()
  vi.restoreAllMocks()
})

async function mountView(answer: Paginated<CookExecutionListEntry> | Error) {
  signIn('cook')
  const list = vi.spyOn(stockCountService, 'listCookExecutions')
  if (answer instanceof Error) list.mockRejectedValue(answer)
  else list.mockResolvedValue(answer)
  router = createRouter({
    history: createMemoryHistory(),
    routes: [
      { path: '/contagem/minhas', name: MY_COUNTS_ROUTE_NAME, component: CookCountsView },
      { path: '/contagem/minhas/:executionId/cartoes/:cardId', name: COOK_CARD_ROUTE_NAME, component: { render: () => null } },
    ],
  })
  await router.push('/contagem/minhas')
  wrapper = mount({ render: () => h(RouterView) }, { global: { plugins: [router, [VueQueryPlugin, { queryClient: new QueryClient({ defaultOptions: { queries: { retry: false } } }) }]] } })
  await flushPromises()
}

describe('CookCountsView', () => {
  it('lists his counts with his cards, with no value nor other responsible', async () => {
    // Stock-Count 57 · case 11
    const second = cookExecutionEntry({ id: '7c8d9e0f-1a2b-4c3d-8e4f-5a6b7c8d9e0f', code: 'CT-0032', display_name: 'Estoque seco', name: 'Estoque seco' })
    await mountView(page([cookExecutionEntry({ cards: [cookCard(), cookCard({ id: 'c2', name: 'Descartáveis', position: 3 })] }), second]))

    expect(wrapper!.get('h1').text()).toBe('Minhas contagens')
    expect(wrapper!.text()).toContain('Os cartões que o administrador atribuiu a você. Meça os insumos e envie cada cartão.')
    expect(wrapper!.findAll('[data-part="cook-count"]')).toHaveLength(2)
    expect(wrapper!.findAll('[data-part="cook-card-row"]')).toHaveLength(3)
    for (const forbidden of ['R$', 'Estoque atual', 'Responsável', 'Nova contagem']) expect(wrapper!.text()).not.toContain(forbidden)

    await wrapper!.findAll('[data-part="cook-card-row"]')[0]!.trigger('click')
    await flushPromises()
    expect(router.currentRoute.value.name).toBe(COOK_CARD_ROUTE_NAME)
    expect(router.currentRoute.value.params).toEqual({ executionId: cookExecutionEntry().id, cardId: cookCard().id })
  })

  it('says there is no card with him when the list is empty', async () => {
    // Stock-Count 57 · case 12
    await mountView(page([]))
    expect(wrapper!.text()).toContain('Nenhum cartão com você agora')
    expect(wrapper!.text()).toContain('Quando o administrador atribuir um cartão de contagem a você, ele aparece aqui.')
  })

  it('marks a count sent to the admin', async () => {
    // Stock-Count 57 · case 13
    await mountView(page([cookExecutionEntry({ status: 'awaiting_validation', cards: [cookCard({ submitted_at: '2026-11-24T13:30:00Z', submitted_by_name: 'Rafael Souza' })] })]))
    expect(wrapper!.get('[data-part="count-status"]').text()).toBe('Enviada ao administrador')
  })

  it('says how many are shown when there are more than one page', async () => {
    // Stock-Count 57 · case 14
    await mountView(page([cookExecutionEntry()], { total_items: 60 }))
    expect(wrapper!.get('[data-part="list-limit"]').text()).toBe('Mostrando 50 de 60 contagens.')
  })

  it('shows the error with "Tentar novamente"', async () => {
    await mountView(new Error('Network Error'))
    expect(wrapper!.text()).toContain('Não foi possível carregar as contagens')
    expect(wrapper!.findAll('button').some((node) => node.text() === 'Tentar novamente')).toBe(true)
  })
})
