import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeAll, beforeEach, describe, expect, it, vi } from 'vitest'
import { h } from 'vue'
import { createMemoryHistory, createRouter, RouterView, type Router } from 'vue-router'

import type { Role } from '@/features/auth/types'
import { ApiError } from '@/shared/api/errors'
import { BaseSelect, BaseTooltipProvider } from '@/shared/components'

import CauseSelect from '../components/CauseSelect.vue'
import { EXECUTION_ROUTE_NAME, OVERVIEW_ROUTE_NAME, RESULT_ROUTE_NAME, REVIEW_ROUTE_NAME } from '../constants'
import { ASSIGNED_EVENT, executionInProgress, executionItem, NOW, page, RESPONSIBLES, RESULT_ITEMS, RESULT_SUMMARY, SALES_STATUS } from '../fixtures'
import { requireAdmin } from '../route'
import { stockCountService } from '../service'
import { LATER_ROUTES, signIn } from '../test-utils'
import type { Execution, ResultItem } from '../types'
import ReviewView from './ReviewView.vue'

const SENT = executionInProgress({ status: 'awaiting_validation', submitted_at: '2026-11-24T12:15:00Z', progress: { total: 15, counted: 14, pending: 0, excluded: 1 } })
const MOVED = RESULT_ITEMS.filter((item) => item.moved_during_count)
const EXCLUDED = executionItem({
  id: '9e0f1a2b-3c4d-4e5f-8a6b-7c8d9e0f1a2b',
  status: 'excluded',
  item: { ...executionItem().item, name: 'Água com Gás 500 ml' },
  excluded: { reason: 'Garrafa quebrada, item descontinuado.', by: 'Carlos André', at: '2026-11-24T12:00:00Z' },
})
let wrapper: VueWrapper | undefined
let router: Router

beforeAll(() => {
  Element.prototype.scrollIntoView = () => {}
})

beforeEach(() => {
  setActivePinia(createPinia())
  vi.useFakeTimers({ toFake: ['Date'] })
  vi.setSystemTime(NOW)
  vi.spyOn(stockCountService, 'getResult').mockResolvedValue(page(RESULT_ITEMS, { total_items: 14 }))
  vi.spyOn(stockCountService, 'getResultSummary').mockResolvedValue(RESULT_SUMMARY)
  vi.spyOn(stockCountService, 'listExcludedItems').mockResolvedValue([EXCLUDED])
  vi.spyOn(stockCountService, 'listAllResultItems').mockImplementation(async (_id, divergence) =>
    divergence === 'moved' ? MOVED : RESULT_ITEMS.filter((item) => (divergence === 'shortage' ? item.difference.startsWith('-') : !item.difference.startsWith('-') && Number(item.difference) > 0)),
  )
  vi.spyOn(stockCountService, 'getSalesStatus').mockResolvedValue(SALES_STATUS)
  vi.spyOn(stockCountService, 'listResponsibles').mockResolvedValue(RESPONSIBLES)
  vi.spyOn(stockCountService, 'listExecutionEvents').mockResolvedValue(page([]))
})

afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
  document.body.innerHTML = ''
  vi.useRealTimers()
  vi.restoreAllMocks()
})

async function mountView(execution: Execution | Error = SENT, role: Role = 'admin', query = '') {
  signIn(role)
  if (execution instanceof Error) vi.spyOn(stockCountService, 'getExecution').mockRejectedValue(execution)
  else vi.spyOn(stockCountService, 'getExecution').mockResolvedValue(execution)
  router = createRouter({
    history: createMemoryHistory(),
    routes: [
      { path: '/contagem', name: OVERVIEW_ROUTE_NAME, component: { render: () => null } },
      { path: '/contagem/execucoes/:executionId/conferencia', name: REVIEW_ROUTE_NAME, component: ReviewView, beforeEnter: requireAdmin },
      ...LATER_ROUTES.filter((record) => record.name !== REVIEW_ROUTE_NAME),
    ],
  })
  await router.push(`/contagem/execucoes/${SENT.id}/conferencia${query}`)
  wrapper = mount(
    { render: () => h(BaseTooltipProvider, () => h(RouterView)) },
    {
      attachTo: document.body,
      global: { plugins: [router, [VueQueryPlugin, { queryClient: new QueryClient({ defaultOptions: { queries: { retry: false } } }) }]] },
    },
  )
  await flushPromises()
}

const button = (text: string) => wrapper!.findAll('button').find((node) => node.text() === text)
const dialogButton = (text: string) => [...document.querySelectorAll<HTMLButtonElement>('[role="dialog"] button')].find((node) => node.textContent?.trim() === text)!
const accept = (item: ResultItem) => async () => {
  await button('Revisar itens')!.trigger('click')
  await flushPromises()
  const card = [...document.querySelectorAll<HTMLElement>('[data-part="moved-item"]')].find((node) => node.textContent?.includes(item.item.name))!
  ;[...card.querySelectorAll('button')].find((node) => node.textContent?.trim() === 'Aceitar movimento')!.click()
  await flushPromises()
  dialogButton('Fechar').click()
  await flushPromises()
}
async function menuOf(rowIndex: number, item: string) {
  await wrapper!.findAll('tbody tr')[rowIndex]!.get('[data-part="item-menu"]').trigger('keydown', { key: 'Enter' })
  await flushPromises()
  ;[...document.querySelectorAll<HTMLElement>('[role="menuitem"]')].find((node) => node.textContent?.trim() === item)!.click()
  await flushPromises()
}
async function menuOfCount(item: string) {
  await wrapper!.get('[data-part="execution-menu"]').trigger('keydown', { key: 'Enter' })
  await flushPromises()
  ;[...document.querySelectorAll<HTMLElement>('[role="menuitem"]')].find((node) => node.textContent?.trim() === item)!.click()
  await flushPromises()
}
async function type(text: string) {
  const textarea = document.querySelector<HTMLTextAreaElement>('[role="dialog"] textarea')!
  textarea.value = text
  textarea.dispatchEvent(new Event('input'))
  await flushPromises()
}

describe('ReviewView', () => {
  it('shows the header, the notices, the cards, the table and the excluded items', async () => {
    // Stock-Count 11 · case 28
    await mountView()

    expect(wrapper!.get('h1').text()).toBe('Bebidas e Bar · CT-0031')
    expect(wrapper!.text()).toContain('Aguardando validação')
    expect(wrapper!.get('[data-part="started"]').text()).toBe('Hoje, 09:15')
    expect(wrapper!.get('[data-part="sales-notice"]').text()).toContain('As vendas estão lançadas só até 22/11')
    expect(wrapper!.get('[data-part="moved-notice"]').text()).toContain('Falta decidir 1 de 1.')
    expect(wrapper!.get('[data-part="summary-net"]').text()).toContain('−R$ 176,40')
    expect(wrapper!.findAll('tbody tr')).toHaveLength(5)
    expect(wrapper!.get('[data-part="excluded-item"]').text()).toContain('Água com Gás 500 ml')
  })

  it('keeps "Validar contagem" off while a moved item is not decided', async () => {
    // Stock-Count 11 · case 29
    await mountView()
    expect(button('Validar contagem')!.attributes()).toHaveProperty('disabled')
    expect(wrapper!.get('[data-part="moved-footer"]').text()).toBe('0 de 1 item movimentado revisado. Revise-o para poder validar.')
  })

  it('turns it on once every moved item is decided, and opens the dialog', async () => {
    // Stock-Count 11 · case 30
    await mountView()
    await accept(MOVED[0]!)()

    expect(button('Validar contagem')!.attributes()).not.toHaveProperty('disabled')
    expect(wrapper!.find('[data-part="moved-footer"]').exists()).toBe(false)
    await button('Validar contagem')!.trigger('click')
    await flushPromises()
    expect(document.querySelector('[role="dialog"]')!.textContent).toContain('Validar a contagem CT-0031?')
  })

  it.each([
    ['in_progress', EXECUTION_ROUTE_NAME],
    ['completed', RESULT_ROUTE_NAME],
    ['cancelled', EXECUTION_ROUTE_NAME],
  ] as const)('takes a %s count to its screen', async (status, target) => {
    // Stock-Count 11 · case 31
    await mountView(executionInProgress({ status }))
    expect(router.currentRoute.value.name).toBe(target)
  })

  it('takes the stockist to the overview', async () => {
    // Stock-Count 11 · case 32
    await mountView(SENT, 'stockist')
    expect(router.currentRoute.value.name).toBe(OVERVIEW_ROUTE_NAME)
  })

  it('shows the states of frame 25', async () => {
    // Stock-Count 11 · case 33
    vi.mocked(stockCountService.getResult).mockRejectedValueOnce(new ApiError(409, 'RESULT_NOT_AVAILABLE', 'x'))
    await mountView()
    expect(wrapper!.text()).toContain('Resultado ainda não disponível')
    expect(button('Voltar ao progresso')).toBeDefined()
    wrapper!.unmount()

    vi.mocked(stockCountService.getResultSummary).mockResolvedValueOnce({ ...RESULT_SUMMARY, items_with_difference: 0 })
    await mountView()
    expect(wrapper!.get('[data-part="no-divergence"]').text()).toContain('Todos os 14 itens conferidos bateram com o saldo de referência. Acuracidade de 100%.')
    wrapper!.unmount()

    vi.mocked(stockCountService.getResult).mockResolvedValue(page([]))
    await mountView(SENT, 'admin', '?busca=xyz')
    expect(wrapper!.text()).toContain('Nenhum item encontrado')
    expect(button('Limpar filtros')).toBeDefined()
    wrapper!.unmount()

    vi.mocked(stockCountService.getResultSummary).mockResolvedValueOnce({ ...RESULT_SUMMARY, items_counted: 0, items_excluded: 15 })
    await mountView()
    expect(wrapper!.get('[data-part="all-excluded"]').text()).toContain('Todos os itens foram excluídos. Cancele a contagem; ela não pode ser validada.')
    expect(button('Validar contagem')!.attributes()).toHaveProperty('disabled')
    wrapper!.unmount()

    await mountView(new Error('Network Error'))
    expect(wrapper!.text()).toContain('Não foi possível carregar o resultado')
    wrapper!.unmount()

    await mountView(new ApiError(404, 'EXECUTION_NOT_FOUND', 'x'))
    expect(wrapper!.text()).toContain('Contagem não encontrada')
  })

  it('writes the filters in the URL and asks the API on page 1', async () => {
    // Stock-Count 11 · case 34
    await mountView(SENT, 'admin', '?pagina=2')
    wrapper!.findAllComponents(BaseSelect).find((select) => select.props('label') === 'Filtrar por divergência')!.vm.$emit('update:modelValue', 'shortage')
    await flushPromises()
    expect(router.currentRoute.value.query).toEqual({ divergencia: 'faltas' })
    expect(vi.mocked(stockCountService.getResult).mock.lastCall![1]).toEqual({ search: '', groupId: null, divergence: 'shortage', page: 1 })

    wrapper!.findAllComponents(BaseSelect).find((select) => select.props('label') === 'Filtrar por grupo')!.vm.$emit('update:modelValue', SENT.groups[1]!.id)
    await flushPromises()
    expect(router.currentRoute.value.query).toEqual({ divergencia: 'faltas', grupo: SENT.groups[1]!.id })
  })

  it('asks a recount of an item and goes to the progress', async () => {
    // Stock-Count 11 · case 35
    vi.spyOn(stockCountService, 'getExecutionItem').mockResolvedValue(executionItem())
    const recount = vi.spyOn(stockCountService, 'requestRecount').mockResolvedValue(executionItem())
    await mountView()

    await menuOf(0, 'Pedir recontagem')
    await type('Diferença grande demais')
    dialogButton('Pedir recontagem').click()
    await flushPromises()
    expect(recount).toHaveBeenCalledWith(SENT.id, RESULT_ITEMS[0]!.id, { version: 3, reason: 'Diferença grande demais' })
    expect(router.currentRoute.value.name).toBe(EXECUTION_ROUTE_NAME)
  })

  it('does not read the result again once the recount takes the count back to in progress', async () => {
    // Verification V7 (2026-11-26): the refetch answered 409 RESULT_NOT_AVAILABLE three times
    vi.spyOn(stockCountService, 'getExecutionItem').mockResolvedValue(executionItem())
    vi.spyOn(stockCountService, 'requestRecount').mockResolvedValue(executionItem())
    await mountView()
    const reads = () => [
      vi.mocked(stockCountService.getResult).mock.calls.length,
      vi.mocked(stockCountService.getResultSummary).mock.calls.length,
      vi.mocked(stockCountService.listAllResultItems).mock.calls.length,
    ]
    const before = reads()
    vi.mocked(stockCountService.getExecution).mockResolvedValue(executionInProgress())

    await menuOf(0, 'Pedir recontagem')
    await type('Diferença grande demais')
    dialogButton('Pedir recontagem').click()
    await flushPromises()
    expect(router.currentRoute.value.name).toBe(EXECUTION_ROUTE_NAME)
    expect(reads()).toEqual(before)
  })

  it('keeps the review and the recount dialog with the error when the recount fails', async () => {
    vi.spyOn(stockCountService, 'getExecutionItem').mockResolvedValue(executionItem())
    vi.spyOn(stockCountService, 'requestRecount').mockRejectedValue(new ApiError(422, 'RECOUNT_RESPONSIBLE_INVALID', 'x'))
    await mountView()
    const reads = vi.mocked(stockCountService.getResult).mock.calls.length

    await menuOf(0, 'Pedir recontagem')
    await type('Diferença grande demais')
    dialogButton('Pedir recontagem').click()
    await flushPromises()
    expect(router.currentRoute.value.name).toBe(REVIEW_ROUTE_NAME)
    expect(document.querySelector('[role="dialog"]')!.textContent).toContain('Escolha um administrador ou estoquista ativo.')
    expect(wrapper!.findAll('tbody tr').length).toBeGreaterThan(0)
    // the failed action invalidates: the review reads its result again
    expect(vi.mocked(stockCountService.getResult).mock.calls.length).toBeGreaterThan(reads)
  })

  it('does not read the result again once the count is cancelled', async () => {
    // Verification V7 (2026-11-26): a cancelled count has no result either
    vi.spyOn(stockCountService, 'cancelExecution').mockResolvedValue(executionInProgress({ status: 'cancelled' }))
    await mountView()
    const before = vi.mocked(stockCountService.getResult).mock.calls.length
    vi.mocked(stockCountService.getExecution).mockResolvedValue(executionInProgress({ status: 'cancelled' }))

    await menuOfCount('Cancelar contagem')
    await type('Contagem aberta por engano')
    dialogButton('Cancelar contagem').click()
    await flushPromises()
    expect(stockCountService.cancelExecution).toHaveBeenCalled()
    expect(vi.mocked(stockCountService.getResult).mock.calls.length).toBe(before)
  })

  it('excludes an item and reads the result again', async () => {
    // Stock-Count 11 · case 36
    vi.spyOn(stockCountService, 'getExecutionItem').mockResolvedValue(executionItem())
    const exclude = vi.spyOn(stockCountService, 'excludeItem').mockResolvedValue(executionItem({ status: 'excluded' }))
    await mountView()
    const reads = vi.mocked(stockCountService.getResultSummary).mock.calls.length

    await menuOf(0, 'Excluir item')
    await type('Garrafa quebrada no transporte')
    dialogButton('Excluir item').click()
    await flushPromises()
    expect(exclude).toHaveBeenCalledWith(SENT.id, RESULT_ITEMS[0]!.id, { version: 3, reason: 'Garrafa quebrada no transporte' })
    expect(wrapper!.text()).toContain('Item excluído.')
    expect(vi.mocked(stockCountService.getResultSummary).mock.calls.length).toBeGreaterThan(reads)
    expect(stockCountService.listExcludedItems).toHaveBeenCalledTimes(2)
  })

  it('validates with the cause chosen and "unidentified" for the others', async () => {
    // Stock-Count 11 · case 37
    const validate = vi.spyOn(stockCountService, 'validateExecution').mockResolvedValue(executionInProgress({ status: 'completed' }))
    await mountView()
    wrapper!.findAllComponents(CauseSelect)[0]!.vm.$emit('change', 'breakage')
    await accept(MOVED[0]!)()

    await button('Validar contagem')!.trigger('click')
    await flushPromises()
    dialogButton('Validar contagem').click()
    await flushPromises()

    expect(validate).toHaveBeenCalledWith(SENT.id, {
      accepted_moved_item_ids: [MOVED[0]!.id],
      causes: [
        { item_id: RESULT_ITEMS[0]!.id, cause: 'breakage' },
        { item_id: RESULT_ITEMS[2]!.id, cause: 'unidentified' },
        { item_id: RESULT_ITEMS[1]!.id, cause: 'unidentified' },
        { item_id: RESULT_ITEMS[4]!.id, cause: 'unidentified' },
      ],
    })
    expect(router.currentRoute.value.name).toBe(RESULT_ROUTE_NAME)
  })

  it('shows the expected and the value of a blind count to the admin, with only the calls of the contract', async () => {
    // Stock-Count 11 · case 38
    const itemReads = vi.spyOn(stockCountService, 'getExecutionItem')
    const itemLists = vi.spyOn(stockCountService, 'listExecutionItems')
    await mountView(executionInProgress({ ...SENT, modality: 'blind' }))
    expect(wrapper!.findAll('[data-part="expected"]')[0]!.text()).toBe('48 un')
    expect(wrapper!.findAll('[data-part="value"]')[0]!.text()).toBe('−R$ 87,50')
    // The excluded block is mocked above (listExcludedItems): no other item read
    expect(itemReads).not.toHaveBeenCalled()
    expect(itemLists).not.toHaveBeenCalled()
  })

  it('counts only the counted items in the footer', async () => {
    // Stock-Count 11 · case 43
    vi.mocked(stockCountService.getResult).mockResolvedValue(page(RESULT_ITEMS, { total_items: 14, total_pages: 3 }))
    await mountView()
    expect(wrapper!.text()).toMatch(/Exibindo\s*1\s*a\s*5\s*de\s*14\s*itens/)
  })

  it('keeps the validate dialog open with the message when the divergent items cannot be read', async () => {
    const validate = vi.spyOn(stockCountService, 'validateExecution')
    vi.mocked(stockCountService.listAllResultItems).mockImplementation(async (_id, divergence) => {
      if (divergence === 'moved') return []
      throw new Error('Network Error')
    })
    await mountView()

    await button('Validar contagem')!.trigger('click')
    await flushPromises()
    dialogButton('Validar contagem').click()
    await flushPromises()
    expect(validate).not.toHaveBeenCalled()
    expect(document.querySelector('[role="dialog"]')!.textContent).toContain('Não foi possível validar agora. Tente novamente.')
  })

  it('shows the trail with the change of responsible (Stock-Count 14 · case 9)', async () => {
    vi.mocked(stockCountService.listExecutionEvents).mockResolvedValue(page([ASSIGNED_EVENT]))
    await mountView(SENT)

    const trail = wrapper!.get('[aria-labelledby="timeline-title"]')
    expect(trail.text()).toContain('Histórico da contagem')
    expect(trail.get('[data-part="event-title"]').text()).toBe('Responsável alterado')
    expect(trail.get('[data-part="event-detail"]').text()).toBe('De Marcos Silva para Davi Santos.')
    expect(trail.text()).toContain('Carlos André')
  })
})
