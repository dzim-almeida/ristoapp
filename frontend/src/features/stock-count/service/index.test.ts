import MockAdapter from 'axios-mock-adapter'
import { afterEach, beforeEach, describe, expect, it } from 'vitest'

import { http } from '@/shared/api/client'
import { configureSession } from '@/shared/api/session'

import {
  CATEGORIES,
  EXECUTIONS,
  ITEM_GROUP_OPTIONS,
  ITEM_OPTIONS,
  MARCOS,
  OVERVIEW,
  RESPONSIBLES,
  SELECTION_PREVIEW,
  executionDetail,
  executionInProgress,
  executionItem,
  COUNT_LABEL_READ,
  cookCard,
  cookExecution,
  cookExecutionEntry,
  CMV_CYCLES,
  CYCLE_DETAIL,
  REPORT,
  ITEM_LABELS,
  PENDINGS,
  SEMI_ITEM,
  RESULT_ITEMS,
  page,
  validatedCount,
} from '@/features/stock-count/test-support/fixtures'
import { stockCountService } from '.'

const PERSON = RESPONSIBLES[0]!.id

describe('stockCountService', () => {
  let mock: MockAdapter

  beforeEach(() => {
    configureSession({ getAccessToken: () => 'token', refreshSession: () => Promise.reject(new Error('x')), onSessionExpired: () => {} })
    mock = new MockAdapter(http)
  })

  afterEach(() => {
    mock.restore()
  })

  it('sends the filters of the executions as the API names them', async () => {
    // Stock-Count 07 · case 09
    mock.onGet('/stock-count/executions').reply(200, { success: true, ...page(EXECUTIONS) })

    const result = await stockCountService.listExecutions({
      search: 'CT-0031',
      origin: 'correction',
      responsibleId: PERSON,
      status: 'completed',
      dateFrom: '2026-11-01',
      dateTo: '2026-11-24',
      page: 3,
    })

    expect(mock.history.get[0]!.params).toEqual({
      search: 'CT-0031',
      origin: 'correction',
      responsible_id: PERSON,
      status: 'completed',
      date_from: '2026-11-01',
      date_to: '2026-11-24',
      page: 3,
      page_size: 20,
    })
    expect(result.data).toHaveLength(6)
  })

  it('reads the overview and the responsibles', async () => {
    mock.onGet('/stock-count/overview').reply(200, { success: true, data: OVERVIEW })
    mock.onGet('/stock-count/responsibles').reply(200, { success: true, data: RESPONSIBLES })

    expect(await stockCountService.getOverview()).toEqual(OVERVIEW)
    expect(await stockCountService.listResponsibles()).toEqual(RESPONSIBLES)
  })

  it('refuses an answer outside the contract', async () => {
    mock.onGet('/stock-count/overview').reply(200, { success: true, data: { ...OVERVIEW, in_progress: 'two' } })

    await expect(stockCountService.getOverview()).rejects.toThrow()
  })
})

describe('stockCountService, the options of the selection (Stock-Count 08)', () => {
  let mock: MockAdapter

  beforeEach(() => {
    configureSession({ getAccessToken: () => 'token', refreshSession: () => Promise.reject(new Error('x')), onSessionExpired: () => {} })
    mock = new MockAdapter(http)
  })

  afterEach(() => {
    mock.restore()
  })

  it.each([
    ['raw', { kind: 'raw', is_resale: false }],
    ['resale', { is_resale: true }],
    ['semi_prepared', { kind: 'semi_prepared' }],
  ] as const)('searches the active items of the type %s', async (type, typeParams) => {
    // Stock-Count 08 · case 04
    mock.onGet('/inventory/items').reply(200, { success: true, ...page(ITEM_OPTIONS) })

    await stockCountService.searchItems({ search: 'suco', categoryId: CATEGORIES[0]!.id, type })

    expect(mock.history.get[0]!.params).toEqual({
      search: 'suco',
      category_id: CATEGORIES[0]!.id,
      status: 'active',
      page_size: 100,
      ...typeParams,
    })
  })

  it('reads an item without a category, optional since Inventory 47', async () => {
    const plain = { ...ITEM_OPTIONS[0]!, category: null }
    mock.onGet('/inventory/items').reply(200, { success: true, ...page([plain, ITEM_OPTIONS[1]!]) })

    const { data } = await stockCountService.searchItems({ search: 'suco', categoryId: null, type: null })

    expect(data.map((item) => item.category)).toEqual([null, ITEM_OPTIONS[1]!.category])
  })

  it('reads the item group options', async () => {
    // Stock-Count 55 · case 34
    mock.onGet('/inventory/groups/options').reply(200, { success: true, data: ITEM_GROUP_OPTIONS })

    expect(await stockCountService.listItemGroupOptions()).toEqual(ITEM_GROUP_OPTIONS)
  })
})

describe('stockCountService, executions (Stock-Count 09 and 54)', () => {
  let mock: MockAdapter

  beforeEach(() => {
    configureSession({ getAccessToken: () => 'token', refreshSession: () => Promise.reject(new Error('x')), onSessionExpired: () => {} })
    mock = new MockAdapter(http)
  })

  afterEach(() => {
    mock.restore()
  })

  it('previews and creates a named count', async () => {
    // Stock-Count 09 · case 04
    mock.onPost('/stock-count/executions/preview').reply(200, { success: true, data: SELECTION_PREVIEW })
    mock.onPost('/stock-count/executions').reply(201, { success: true, data: executionDetail({ status: 'draft' }) })

    const preview = await stockCountService.previewSelection({ scope: 'item_groups', item_group_ids: [ITEM_GROUP_OPTIONS[0]!.id] })
    await stockCountService.createExecution({ scope: 'all', name: 'Câmara fria', responsible_id: null, modality: 'open', instructions: null, start: true })

    expect(JSON.parse(mock.history.post[0]!.data)).toEqual({ scope: 'item_groups', item_group_ids: [ITEM_GROUP_OPTIONS[0]!.id] })
    // The caller is the default responsible: null is not sent
    expect(JSON.parse(mock.history.post[1]!.data)).toEqual({ scope: 'all', name: 'Câmara fria', modality: 'open', instructions: null, start: true })
    expect(preview.item_count).toBe(38)
  })

  it('reads the items and writes the measurements and the actions of an execution', async () => {
    // Stock-Count 10 · case 06
    const id = executionDetail().id
    const item = executionItem()
    mock.onGet(`/stock-count/executions/${id}/items`).reply(200, { success: true, ...page([item]) })
    mock.onPatch(`/stock-count/executions/${id}/items/${item.id}`).reply(200, { success: true, data: { ...item, version: 4 } })
    for (const action of ['start', 'submit', 'assign', 'cancel']) {
      mock.onPost(`/stock-count/executions/${id}/${action}`).reply(200, { success: true, data: executionInProgress() })
    }

    await stockCountService.listExecutionItems(id, { groupId: ITEM_GROUP_OPTIONS[0]!.id, status: 'pending', search: ' cerv ', page: 2, pageSize: 50 })
    await stockCountService.listExecutionItems(id, { groupId: null, status: null, search: '', page: 1, pageSize: 6 })
    const saved = await stockCountService.saveMeasurements(id, item.id, { version: 3, measurements: [{ quantity: '2', unit: 'un' }] })
    await stockCountService.startExecution(id)
    await stockCountService.finalizeExecution(id)
    await stockCountService.assignExecution(id, MARCOS.id)
    await stockCountService.cancelExecution(id, 'Contagem aberta por engano.')

    expect(mock.history.get[0]!.params).toEqual({ group_id: ITEM_GROUP_OPTIONS[0]!.id, status: 'pending', search: 'cerv', page: 2, page_size: 50 })
    expect(mock.history.get[1]!.params).toEqual({ page: 1, page_size: 6 })
    expect(JSON.parse(mock.history.patch[0]!.data)).toEqual({ version: 3, measurements: [{ quantity: '2', unit: 'un' }] })
    expect(saved.version).toBe(4)
    expect(mock.history.post.map((request) => request.url)).toEqual([
      `/stock-count/executions/${id}/start`,
      `/stock-count/executions/${id}/submit`,
      `/stock-count/executions/${id}/assign`,
      `/stock-count/executions/${id}/cancel`,
    ])
    expect(JSON.parse(mock.history.post[2]!.data)).toEqual({ responsible_id: MARCOS.id })
    expect(JSON.parse(mock.history.post[3]!.data)).toEqual({ reason: 'Contagem aberta por engano.' })
  })

  it('submits and assigns a card, and finalizes the count (Stock-Count 56 · case 36)', async () => {
    const id = executionDetail().id
    const card = executionInProgress().groups[0]!
    mock.onPost(`/stock-count/executions/${id}/cards/${card.id}/submit`).reply(200, { success: true, data: executionInProgress() })
    mock.onPost(`/stock-count/executions/${id}/cards/${card.id}/assign`).reply(200, { success: true, data: executionInProgress() })
    mock.onPost(`/stock-count/executions/${id}/submit`).reply(200, { success: true, data: executionInProgress() })

    const submitted = await stockCountService.submitCard(id, card.id)
    await stockCountService.assignCard(id, card.id, MARCOS.id)
    await stockCountService.finalizeExecution(id)

    expect(submitted.groups[0]!.submitted_at).toBeNull()
    expect(mock.history.post.map((request) => request.url)).toEqual([
      `/stock-count/executions/${id}/cards/${card.id}/submit`,
      `/stock-count/executions/${id}/cards/${card.id}/assign`,
      `/stock-count/executions/${id}/submit`,
    ])
    expect(JSON.parse(mock.history.post[1]!.data)).toEqual({ responsible_id: MARCOS.id })
  })

  it('reads the counts of the cook, one count and sends his card (Stock-Count 57)', async () => {
    const entry = cookExecutionEntry()
    const card = cookCard()
    mock.onGet('/stock-count/executions').reply(200, { success: true, ...page([entry]) })
    mock.onGet(`/stock-count/executions/${entry.id}`).reply(200, { success: true, data: cookExecution() })
    mock.onPost(`/stock-count/executions/${entry.id}/cards/${card.id}/submit`).reply(200, { success: true, data: cookExecution() })

    const list = await stockCountService.listCookExecutions()
    const detail = await stockCountService.getCookExecution(entry.id)
    const sent = await stockCountService.submitCookCard(entry.id, card.id)

    expect(list.data[0]!.cards).toHaveLength(1)
    expect(mock.history.get[0]!.params).toEqual({ page: 1, page_size: 50 })
    expect(detail.instructions).toBe('Contar primeiro a geladeira do salão.')
    expect(sent.cards[0]!.id).toBe(card.id)
  })

  it('reads the result and writes the review actions', async () => {
    // Stock-Count 11 · case 06
    const id = executionDetail().id
    const itemId = RESULT_ITEMS[0]!.id
    mock.onGet(`/stock-count/executions/${id}/result`).reply(200, { success: true, ...page(RESULT_ITEMS) })
    mock.onPost(`/stock-count/executions/${id}/items/${itemId}/exclude`).reply(200, { success: true, data: executionItem({ status: 'excluded' }) })
    mock.onPost(`/stock-count/executions/${id}/items/${itemId}/recount`).reply(200, { success: true, data: executionItem() })
    mock.onPost(`/stock-count/executions/${id}/validate`).reply(200, { success: true, data: executionInProgress({ status: 'completed' }) })

    await stockCountService.getResult(id, { search: ' vodka ', groupId: ITEM_GROUP_OPTIONS[1]!.id, divergence: 'shortage', page: 2 })
    await stockCountService.getResult(id, { search: '', groupId: null, divergence: 'all', page: 1 })
    await stockCountService.excludeItem(id, itemId, { version: 3, reason: 'Garrafa quebrada.' })
    await stockCountService.requestRecount(id, itemId, { version: 3, reason: 'Diferença grande demais.', responsible_id: MARCOS.id })
    const body = {
      purchases_attested: true,
      causes: [{ item_id: itemId, cause: 'breakage' as const }],
      accepted_surpluses: [{ item_id: RESULT_ITEMS[1]!.id, reason: 'Sobra conferida na câmara fria.' }],
      kept_surpluses: [],
      found_labels: [{ portion_id: ITEM_LABELS[2]!.portion_id, action: 'justify' as const, reason: 'A porção continua usada na cozinha.' }],
      discards: [],
      unread_labels: [],
      read_reversals: [],
    }
    await stockCountService.validateExecution(id, body)

    expect(mock.history.get[0]!.params).toEqual({ search: 'vodka', group_id: ITEM_GROUP_OPTIONS[1]!.id, divergence: 'shortage', page: 2, page_size: 20 })
    expect(mock.history.get[1]!.params).toEqual({ page: 1, page_size: 20 })
    expect(JSON.parse(mock.history.post[0]!.data)).toEqual({ version: 3, reason: 'Garrafa quebrada.' })
    expect(JSON.parse(mock.history.post[1]!.data)).toEqual({ version: 3, reason: 'Diferença grande demais.', responsible_id: MARCOS.id })
    expect(JSON.parse(mock.history.post[2]!.data)).toEqual(body)
  })

  it('asks the recount of several items in one request (pending item 16)', async () => {
    const id = executionDetail().id
    mock.onPost(`/stock-count/executions/${id}/recount`).reply(200, { success: true, data: [executionItem(), executionItem()] })

    const rows = await stockCountService.requestRecountBatch(id, {
      items: [{ item_id: RESULT_ITEMS[0]!.id, version: 2 }, { item_id: RESULT_ITEMS[1]!.id, version: 4 }],
      reason: 'Diferença grande demais.',
    })

    expect(rows).toHaveLength(2)
    expect(JSON.parse(mock.history.post[0]!.data)).toEqual({
      items: [{ item_id: RESULT_ITEMS[0]!.id, version: 2 }, { item_id: RESULT_ITEMS[1]!.id, version: 4 }],
      reason: 'Diferença grande demais.',
    })
  })

  it('reads the trail and creates a correction', async () => {
    // Stock-Count 12 · case 08
    const id = executionDetail().id
    mock.onGet(`/stock-count/executions/${id}/events`).reply(200, { success: true, ...page([]) })
    mock.onPost(`/stock-count/executions/${id}/corrections`).reply(201, { success: true, data: executionInProgress({ origin: 'correction', status: 'draft' }) })

    await stockCountService.listExecutionEvents(id)
    await stockCountService.createCorrection(id, { name: 'Correção', item_ids: [RESULT_ITEMS[0]!.id], modality: 'blind', instructions: null, start: false })

    expect(mock.history.get[0]!.params).toEqual({ page: 1, page_size: 50 })
    expect(JSON.parse(mock.history.post[0]!.data)).toEqual({ name: 'Correção', item_ids: [RESULT_ITEMS[0]!.id], modality: 'blind', instructions: null, start: false })
  })

  it('creates a late count of a closing with its responsible, modality and start (Stock-Count 32 §9)', async () => {
    const closing = executionDetail({ kind: 'closing' }).id
    mock.onPost(`/stock-count/executions/${closing}/late-counts`).reply(201, { success: true, data: executionDetail({ kind: 'late' }) })

    const created = await stockCountService.createLateCount(closing, { name: 'Tardia', modality: 'blind', start: false })

    expect(created.kind).toBe('late')
    expect(JSON.parse(mock.history.post[0]!.data)).toEqual({ name: 'Tardia', modality: 'blind', start: false })
  })

  it('reads and removes the labels of the count, reads the pendings and restarts a measurement', async () => {
    // Stock-Count 19 · cases 01, 07 and 10
    const id = executionDetail().id
    const lot = ITEM_LABELS[0]!.lot_id
    mock.onPost(`/stock-count/executions/${id}/labels`).reply(201, { success: true, data: COUNT_LABEL_READ })
    mock.onGet(`/stock-count/executions/${id}/items/${SEMI_ITEM.id}/labels`).reply(200, { success: true, data: ITEM_LABELS })
    mock.onDelete(`/stock-count/executions/${id}/items/${SEMI_ITEM.id}/labels/${ITEM_LABELS[0]!.portion_id}`).reply(204)
    mock.onGet(`/stock-count/executions/${id}/pendings`).reply(200, { success: true, data: PENDINGS })
    mock.onPatch(`/stock-count/executions/${id}/items/${SEMI_ITEM.id}`).reply(200, { success: true, data: SEMI_ITEM })

    const read = await stockCountService.readCountLabel(id, { lot_id: lot, portion_number: 1 })
    // The pot whose weight is asked (Stock-Count 70, Revisão 4)
    mock.onGet('/inventory/labels/by-code').reply(200, { success: true, data: { lot: { code: 'L-0240', item_name: 'Creme de Confeiteiro' } } })
    expect(await stockCountService.getLabelOwner({ lot_id: lot, portion_number: 1 })).toEqual({ itemName: 'Creme de Confeiteiro', lotCode: 'L-0240' })
    expect(mock.history.get.at(-1)!.params).toEqual({ lot_id: lot, portion_number: 1 })
    await stockCountService.readCountLabel(id, { code: 'L-0240', weight: '1.25', weight_unit: 'kg' })
    const labels = await stockCountService.listItemLabels(id, SEMI_ITEM.id)
    await stockCountService.removeItemLabel(id, SEMI_ITEM.id, ITEM_LABELS[0]!.portion_id)
    const pendings = await stockCountService.getPendings(id)
    mock.onGet(`/stock-count/executions/${id}/items`).replyOnce(200, { success: true, ...page([SEMI_ITEM], { total_pages: 2 }) })
    mock.onGet(`/stock-count/executions/${id}/items`).replyOnce(200, { success: true, ...page([SEMI_ITEM], { page: 2, total_pages: 2 }) })
    const all = await stockCountService.listAllExecutionItems(id)
    expect(all).toHaveLength(2)
    // Only one group, for the measure mode (Stock-Count 70)
    mock.onGet(`/stock-count/executions/${id}/items`).replyOnce(200, { success: true, ...page([SEMI_ITEM]) })
    await stockCountService.listAllExecutionItems(id, 'g1')
    expect(mock.history.get.at(-1)!.params).toEqual({ group_id: 'g1', page: 1, page_size: 100 })
    expect(mock.history.get.at(-2)!.params).toEqual({ page: 2, page_size: 100 })
    await stockCountService.saveMeasurements(id, SEMI_ITEM.id, { version: 2, measurements: [], restart: true })

    expect(read.item.status).toBe('counted')
    expect(JSON.parse(mock.history.post[0]!.data)).toEqual({ lot_id: lot, portion_number: 1 })
    expect(JSON.parse(mock.history.post[1]!.data)).toEqual({ code: 'L-0240', weight: '1.25', weight_unit: 'kg' })
    expect(labels).toHaveLength(3)
    expect(mock.history.delete).toHaveLength(1)
    expect(pendings.required).toHaveLength(3)
    expect(JSON.parse(mock.history.patch[0]!.data)).toEqual({ version: 2, measurements: [], restart: true })
  })
  it('reads the report, the closed cycles of a period and the cycle that ends at a closing', async () => {
    // Stock-Count 32 · cases 09, 12 and 13 (the contract of GET /stock-count/cmv)
    const id = REPORT.execution.id
    mock.onGet(`/stock-count/executions/${id}/report`).reply(200, { success: true, data: REPORT })
    mock.onGet('/stock-count/cmv').reply(200, { success: true, data: CMV_CYCLES })
    mock.onGet(`/stock-count/cmv/cycles/${id}`).reply(200, { success: true, data: CYCLE_DETAIL })

    const report = await stockCountService.getReport(id)
    const cycles = await stockCountService.getCmvCycles('2026-11-01', '2026-11-30')
    const detail = await stockCountService.getCycle(id)

    expect(report.cycle?.total).toBe('775.70')
    expect(report.cycle_status).toBe('closed')
    expect(mock.history.get[1]!.params).toEqual({ start: '2026-11-01', end: '2026-11-30' })
    expect(cycles.cycles).toHaveLength(3)
    expect(detail.items).toHaveLength(4)
  })

  it('reads and saves the draft of the review decisions (Stock-Count 64 §5)', async () => {
    const id = REPORT.execution.id
    const draft = { surpluses: [{ item_id: 'a', kind: 'kept' as const }], labels: [], pots: [], recounts: [] }
    const data = { version: 1, draft, updated_at: '2026-11-24T12:00:00Z', updated_by_name: 'Marina Alves' }
    mock.onGet(`/stock-count/executions/${id}/review-draft`).reply(200, { success: true, data: { ...data, version: 0, updated_at: null, updated_by_name: null } })
    mock.onPut(`/stock-count/executions/${id}/review-draft`).reply(200, { success: true, data })

    expect((await stockCountService.getReviewDraft(id)).version).toBe(0)
    expect(await stockCountService.saveReviewDraft(id, { version: 0, draft })).toEqual(data)
    expect(JSON.parse(mock.history.put[0]!.data)).toEqual({ version: 0, draft })
  })

  it('reads another page of the validated counts only while there are not enough to compare', async () => {
    // Stock-Count 67 · case 06
    const current = validatedCount(20, '80')
    const second = Array.from({ length: 9 }, (_, n) => validatedCount(n + 1, '70'))
    mock.onGet('/stock-count/executions').reply((config) => {
      const first = config.params.page === 1
      return [200, { success: true, ...page(first ? [current] : second, { page: config.params.page, total_pages: 3 }) }]
    })

    expect(await stockCountService.listPreviousCounts(current)).toHaveLength(7)
    expect(mock.history.get.map((request) => request.params)).toEqual([1, 2].map((number) => ({ status: 'completed', page: number, page_size: 100 })))
  })
})

describe('stockCountService, the day of sales (Stock-Count 61 · case 07)', () => {
  let mock: MockAdapter
  beforeEach(() => {
    mock = new MockAdapter(http)
    configureSession({ getAccessToken: () => 'token', refreshSession: () => Promise.reject(new Error('x')), onSessionExpired: () => {} })
  })
  afterEach(() => mock.restore())

  it('finalizes without a body, with a day and with null, and sets the day of a finalized closing', async () => {
    const id = 'b5c6d7e8-f9a0-4b1c-8d2e-3f4a5b6c7d8e'
    mock.onAny().reply(200, { success: true, data: executionDetail() })
    await stockCountService.finalizeExecution(id)
    await stockCountService.finalizeExecution(id, '2026-11-23')
    await stockCountService.finalizeExecution(id, null)
    await stockCountService.setSalesDay(id, '2026-11-24')
    const sent = [...mock.history.post!, ...mock.history.patch!].map((request) => [request.method, request.url, request.data ? JSON.parse(request.data as string) : undefined])
    expect(sent).toEqual([
      ['post', `/stock-count/executions/${id}/submit`, undefined],
      ['post', `/stock-count/executions/${id}/submit`, { last_sales_day: '2026-11-23' }],
      ['post', `/stock-count/executions/${id}/submit`, { last_sales_day: null }],
      ['patch', `/stock-count/executions/${id}/sales-day`, { last_sales_day: '2026-11-24' }],
    ])
  })
})
