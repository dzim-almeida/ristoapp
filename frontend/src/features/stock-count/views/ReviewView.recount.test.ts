// ReviewView: the recount of the marked items, the cancel and the exclusion of an item.
import { flushPromises } from '@vue/test-utils'
import { describe, expect, it, vi } from 'vitest'

import { ApiError } from '@/shared/api/errors'

import { EXECUTION_ROUTE_NAME, REVIEW_ROUTE_NAME } from '../constants'
import { executionInProgress, executionItem, executionWithCards, executionWithoutCards, PENDINGS, RESULT_ITEMS } from '../test-support/fixtures'
import { stockCountService } from '../service'
import {
  SENT,
  button,
  cancelCount,
  dialogButton,
  menuOf,
  mountView,
  openPendings,
  router,
  setupReviewView,
  type,
  wrapper,
} from '../test-support/review-view-harness'

setupReviewView()

describe('ReviewView', () => {
  async function markItems(...positions: number[]) {
    for (const position of positions) await menuOf(position, 'Marcar para recontagem')
  }
  const requestButton = () => wrapper!.get('[data-part="request-recount"]')
  async function openBatch() {
    await requestButton().trigger('click')
    await flushPromises()
  }

  it('marks items and swaps "Validar e baixar" for "Pedir recontagem (N)" (pending item 16)', async () => {
    await mountView()
    expect(button('Validar e baixar')).toBeDefined()
    await markItems(0, 1)
    expect(requestButton().text()).toContain('Pedir recontagem (2)')
    expect(button('Validar e baixar')).toBeUndefined()
    expect(wrapper!.get('[data-part="validate-hint"]').text()).toContain('2 itens marcados para recontagem')
    await menuOf(0, 'Tirar da recontagem')
    expect(requestButton().text()).toContain('Pedir recontagem (1)')
  })

  it('asks the recount of all the marked items at once and goes to the progress', async () => {
    // Stock-Count 11 · case 35; pending item 16
    vi.spyOn(stockCountService, 'getExecutionItem').mockResolvedValue(executionItem())
    const recount = vi.spyOn(stockCountService, 'requestRecountBatch').mockResolvedValue([executionItem(), executionItem()])
    await mountView()

    await markItems(0, 1)
    await openBatch()
    expect([...document.querySelectorAll('[role="dialog"] [data-part="item-name"]')].map((node) => node.textContent)).toEqual([
      RESULT_ITEMS[0]!.item.name,
      RESULT_ITEMS[1]!.item.name,
    ])
    await type('Diferença grande demais')
    dialogButton('Pedir recontagem de 2 itens').click()
    await flushPromises()
    expect(recount).toHaveBeenCalledTimes(1)
    expect(recount).toHaveBeenCalledWith(SENT.id, {
      items: [
        { item_id: RESULT_ITEMS[0]!.id, version: 3 },
        { item_id: RESULT_ITEMS[1]!.id, version: 3 },
      ],
      reason: 'Diferença grande demais',
    })
    expect(router.currentRoute.value.name).toBe(EXECUTION_ROUTE_NAME)
  })

  it('asks the recount from the drawer of the pendings, with the dialog over it', async () => {
    vi.spyOn(stockCountService, 'getPendings').mockResolvedValue(PENDINGS)
    vi.spyOn(stockCountService, 'getExecutionItem').mockResolvedValue(executionItem())
    await mountView()
    await markItems(0, 1)
    await openPendings()
    dialogButton('Pedir recontagem (2)').click()
    await flushPromises()
    const dialogs = [...document.querySelectorAll('[role="dialog"]')]
    expect(dialogs).toHaveLength(2)
    expect(dialogs[1]!.textContent).toContain('Pedir recontagem de 2 itens')
  })

  it('reopens the cards of the items: a column for the card, each one keeps its responsible, the notice names them (Stock-Count 58)', async () => {
    vi.spyOn(stockCountService, 'getExecutionItem').mockResolvedValue(executionItem())
    const recount = vi.spyOn(stockCountService, 'requestRecountBatch').mockResolvedValue([executionItem(), executionItem()])
    await mountView(executionWithCards())

    await markItems(0, 1)
    await openBatch()
    const dialog = document.querySelector('[role="dialog"]')!
    expect(dialog.textContent).toContain('Os cartões destes itens voltam para medição.')
    expect([...dialog.querySelectorAll('[data-part="item-card"]')].map((node) => node.textContent)).toEqual(['Bebidas do Salão', 'Bebidas do Salão'])
    await type('Diferença grande demais')
    dialogButton('Pedir recontagem de 2 itens').click()
    await flushPromises()
    // No responsible_id: each card goes back to who has it
    expect(recount).toHaveBeenCalledWith(executionWithCards().id, expect.objectContaining({ reason: 'Diferença grande demais' }))
    expect(recount.mock.calls[0]![1]).not.toHaveProperty('responsible_id')
    expect(router.currentRoute.value.name).toBe(EXECUTION_ROUTE_NAME)
    expect(router.options.history.state.notice).toBe('Recontagem de 2 itens pedida. O cartão Bebidas do Salão voltou para o responsável.')
  })

  it('keeps the recount of a count without cards on the whole count (Stock-Count 58 · case 10)', async () => {
    vi.spyOn(stockCountService, 'getExecutionItem').mockResolvedValue(executionItem())
    vi.spyOn(stockCountService, 'requestRecountBatch').mockResolvedValue([executionItem()])
    await mountView(executionWithoutCards())

    await markItems(0)
    await openBatch()
    expect(document.querySelector('[role="dialog"]')!.textContent).toContain('Trocar o responsável reatribui a contagem inteira.')
    expect(document.querySelector('[role="dialog"] [data-part="item-card"]')).toBeNull()
    await type('Diferença grande demais')
    dialogButton('Pedir recontagem de 1 item').click()
    await flushPromises()
    expect(router.options.history.state.notice).toBe('Recontagem de 1 item pedida. A contagem voltou para Marcos Silva.')
  })

  it('does not read the result again once the recount takes the count back to in progress', async () => {
    // Verification V7 (2026-11-26): the refetch answered 409 RESULT_NOT_AVAILABLE three times
    vi.spyOn(stockCountService, 'getExecutionItem').mockResolvedValue(executionItem())
    vi.spyOn(stockCountService, 'requestRecountBatch').mockResolvedValue([executionItem()])
    await mountView()
    const reads = () => [
      vi.mocked(stockCountService.getResult).mock.calls.length,
      vi.mocked(stockCountService.getResultSummary).mock.calls.length,
      vi.mocked(stockCountService.listAllResultItems).mock.calls.length,
    ]
    await markItems(0)
    const before = reads()
    vi.mocked(stockCountService.getExecution).mockResolvedValue(executionInProgress())

    await openBatch()
    await type('Diferença grande demais')
    dialogButton('Pedir recontagem de 1 item').click()
    await flushPromises()
    expect(router.currentRoute.value.name).toBe(EXECUTION_ROUTE_NAME)
    expect(reads()).toEqual(before)
  })

  it('keeps the review, the marks and the dialog with the error when the recount fails', async () => {
    vi.spyOn(stockCountService, 'getExecutionItem').mockResolvedValue(executionItem())
    vi.spyOn(stockCountService, 'requestRecountBatch').mockRejectedValue(new ApiError(422, 'RECOUNT_RESPONSIBLE_INVALID', 'x'))
    await mountView()
    const reads = vi.mocked(stockCountService.getResult).mock.calls.length

    await markItems(0)
    await openBatch()
    await type('Diferença grande demais')
    dialogButton('Pedir recontagem de 1 item').click()
    await flushPromises()
    expect(router.currentRoute.value.name).toBe(REVIEW_ROUTE_NAME)
    expect(document.querySelector('[role="dialog"]')!.textContent).toContain('Escolha um responsável ativo (administrador, estoquista ou cozinheiro).')
    expect(wrapper!.findAll('tbody tr').length).toBeGreaterThan(0)
    expect(requestButton().text()).toContain('Pedir recontagem (1)')
    // the failed action invalidates: the review reads its result again
    expect(vi.mocked(stockCountService.getResult).mock.calls.length).toBeGreaterThan(reads)
  })

  it('does not read the result again once the count is cancelled', async () => {
    // Verification V7 (2026-11-26): a cancelled count has no result either
    vi.spyOn(stockCountService, 'cancelExecution').mockResolvedValue(executionInProgress({ status: 'cancelled' }))
    await mountView()
    const before = vi.mocked(stockCountService.getResult).mock.calls.length
    vi.mocked(stockCountService.getExecution).mockResolvedValue(executionInProgress({ status: 'cancelled' }))

    await cancelCount()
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
})
