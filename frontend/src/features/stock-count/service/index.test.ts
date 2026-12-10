import MockAdapter from 'axios-mock-adapter'
import { afterEach, beforeEach, describe, expect, it } from 'vitest'

import { http } from '@/shared/api/client'
import { configureSession } from '@/shared/api/session'

import {
  CATEGORIES,
  EXECUTIONS,
  GROUP_ITEMS,
  GROUP_OPTIONS,
  GROUPS,
  ITEM_OPTIONS,
  MARCOS,
  OVERVIEW,
  RESPONSIBLES,
  ROUTINE_PREVIEW,
  ROUTINES,
  SELECTION_PREVIEW,
  executionDetail,
  executionInProgress,
  executionItem,
  COUNT_LABEL_READ,
  CMV_CYCLES,
  CYCLE_DETAIL,
  REPORT,
  ITEM_LABELS,
  PENDINGS,
  SEMI_ITEM,
  group,
  RESULT_ITEMS,
  page,
  routineDetail,
} from '@/features/stock-count/test-support/fixtures'
import { stockCountService } from '.'

const GROUP = GROUP_OPTIONS[0]!.id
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

  it('sends the filters of the routines as the API names them', async () => {
    // Stock-Count 07 · case 09
    mock.onGet('/stock-count/routines').reply(200, { success: true, ...page(ROUTINES) })

    const result = await stockCountService.listRoutines({
      search: ' carnes ',
      groupId: GROUP,
      frequency: 'weekly',
      responsibleId: PERSON,
      situation: 'paused',
      page: 2,
    })

    expect(mock.history.get[0]!.params).toEqual({
      search: 'carnes',
      group_id: GROUP,
      frequency: 'weekly',
      responsible_id: PERSON,
      status: 'paused',
      page: 2,
      page_size: 20,
    })
    expect(result.data).toHaveLength(5)
  })

  it('asks the active routines for the situations of an open execution', async () => {
    // D5: "em andamento", "aguardando" and "programada" are derived from the active routines
    mock.onGet('/stock-count/routines').reply(200, { success: true, ...page([]) })

    await stockCountService.listRoutines({ search: '', groupId: null, frequency: null, responsibleId: null, situation: 'in_progress', page: 1 })
    await stockCountService.listRoutines({ search: '', groupId: null, frequency: null, responsibleId: null, situation: null, page: 1 }, 1)

    expect(mock.history.get[0]!.params).toEqual({ status: 'active', page: 1, page_size: 20 })
    expect(mock.history.get[1]!.params).toEqual({ page: 1, page_size: 1 })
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

  it('reads the overview and the options of the filters', async () => {
    mock.onGet('/stock-count/overview').reply(200, { success: true, data: OVERVIEW })
    mock.onGet('/stock-count/groups/options').reply(200, { success: true, data: GROUP_OPTIONS })
    mock.onGet('/stock-count/responsibles').reply(200, { success: true, data: RESPONSIBLES })

    expect(await stockCountService.getOverview()).toEqual(OVERVIEW)
    expect(await stockCountService.listGroupOptions()).toEqual(GROUP_OPTIONS)
    expect(await stockCountService.listResponsibles()).toEqual(RESPONSIBLES)
  })

  it('refuses an answer outside the contract', async () => {
    mock.onGet('/stock-count/overview').reply(200, { success: true, data: { ...OVERVIEW, in_progress: 'two' } })

    await expect(stockCountService.getOverview()).rejects.toThrow()
  })
})

describe('stockCountService, groups (Stock-Count 08)', () => {
  let mock: MockAdapter

  beforeEach(() => {
    configureSession({ getAccessToken: () => 'token', refreshSession: () => Promise.reject(new Error('x')), onSessionExpired: () => {} })
    mock = new MockAdapter(http)
  })

  afterEach(() => {
    mock.restore()
  })

  it('sends the filters of the groups as the API names them', async () => {
    // Stock-Count 08 · case 04
    mock.onGet('/stock-count/groups').reply(200, { success: true, ...page(GROUPS) })

    const result = await stockCountService.listGroups({ search: ' bebidas ', categoryId: CATEGORIES[0]!.id, status: 'inactive', page: 2 })
    await stockCountService.listGroups({ search: '', categoryId: null, status: null, page: 1 })

    expect(mock.history.get[0]!.params).toEqual({ search: 'bebidas', category_id: CATEGORIES[0]!.id, status: 'inactive', page: 2, page_size: 20 })
    expect(mock.history.get[1]!.params).toEqual({ page: 1, page_size: 20 })
    expect(result.data).toHaveLength(5)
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

  it('writes the groups', async () => {
    mock.onPost('/stock-count/groups').reply(201, { success: true, data: group() })
    mock.onPatch(`/stock-count/groups/${group().id}`).reply(200, { success: true, data: group() })
    mock.onPatch(`/stock-count/groups/${group().id}/status`).reply(200, { success: true, data: group({ is_active: false }) })
    mock.onGet(`/stock-count/groups/${group().id}`).reply(200, { success: true, data: group() })
    mock.onGet('/inventory/categories/options').reply(200, { success: true, data: CATEGORIES })

    await stockCountService.createGroup({ name: 'Bebidas', description: null, item_ids: [GROUP_ITEMS[0]!.item_id] })
    await stockCountService.updateGroup(group().id, { name: 'Bebidas do Bar' })
    const inactive = await stockCountService.setGroupStatus(group().id, false)

    expect(JSON.parse(mock.history.post[0]!.data)).toEqual({ name: 'Bebidas', description: null, item_ids: [GROUP_ITEMS[0]!.item_id] })
    expect(JSON.parse(mock.history.patch[0]!.data)).toEqual({ name: 'Bebidas do Bar' })
    expect(JSON.parse(mock.history.patch[1]!.data)).toEqual({ is_active: false })
    expect(inactive.is_active).toBe(false)
    expect((await stockCountService.getGroup(group().id)).items).toHaveLength(3)
    expect(await stockCountService.listCategoryOptions()).toEqual(CATEGORIES)
  })
})

describe('stockCountService, routines and ad hoc counts (Stock-Count 09)', () => {
  let mock: MockAdapter
  const ROUTINE = routineDetail()

  beforeEach(() => {
    configureSession({ getAccessToken: () => 'token', refreshSession: () => Promise.reject(new Error('x')), onSessionExpired: () => {} })
    mock = new MockAdapter(http)
  })

  afterEach(() => {
    mock.restore()
  })

  it('starts an occurrence, cancels a day, previews and creates an ad hoc count', async () => {
    // Stock-Count 09 · case 04
    mock.onPost(`/stock-count/routines/${ROUTINE.id}/occurrences`).reply(200, { success: true, data: executionDetail() })
    mock.onPost(`/stock-count/routines/${ROUTINE.id}/occurrences/cancel`).reply(200, { success: true, data: executionDetail({ status: 'cancelled', day_cancelled: true }) })
    mock.onPost('/stock-count/executions/preview').reply(200, { success: true, data: SELECTION_PREVIEW })
    mock.onPost('/stock-count/executions').reply(201, { success: true, data: executionDetail({ status: 'draft' }) })

    await stockCountService.startOccurrence(ROUTINE.id, '2026-11-24')
    await stockCountService.startOccurrence(ROUTINE.id, '2026-11-24', MARCOS.id)
    await stockCountService.cancelDay(ROUTINE.id, '2026-11-18', 'Feriado municipal na cidade')
    const preview = await stockCountService.previewSelection({ scope: 'groups', group_ids: [GROUP_OPTIONS[0]!.id] })
    await stockCountService.createExecution({ scope: 'all', responsible_id: null, modality: 'open', instructions: null, start: true })

    expect(JSON.parse(mock.history.post[0]!.data)).toEqual({ scheduled_for: '2026-11-24' })
    expect(JSON.parse(mock.history.post[1]!.data)).toEqual({ scheduled_for: '2026-11-24', responsible_id: MARCOS.id })
    expect(JSON.parse(mock.history.post[2]!.data)).toEqual({ scheduled_for: '2026-11-18', reason: 'Feriado municipal na cidade' })
    expect(JSON.parse(mock.history.post[3]!.data)).toEqual({ scope: 'groups', group_ids: [GROUP_OPTIONS[0]!.id] })
    // The caller is the default responsible: null is not sent
    expect(JSON.parse(mock.history.post[4]!.data)).toEqual({ scope: 'all', modality: 'open', instructions: null, start: true })
    expect(preview.item_count).toBe(38)
  })

  it('reads and writes the routines, and the history of one', async () => {
    mock.onGet(`/stock-count/routines/${ROUTINE.id}`).reply(200, { success: true, data: ROUTINE })
    mock.onPost('/stock-count/routines').reply(201, { success: true, data: ROUTINE })
    mock.onPatch(`/stock-count/routines/${ROUTINE.id}`).reply(200, { success: true, data: ROUTINE })
    mock.onPatch(`/stock-count/routines/${ROUTINE.id}/status`).reply(200, { success: true, data: routineDetail({ status: 'paused' }) })
    mock.onPost('/stock-count/routines/preview').reply(200, { success: true, data: ROUTINE_PREVIEW })
    mock.onGet('/stock-count/executions').reply(200, { success: true, ...page(EXECUTIONS) })

    expect((await stockCountService.getRoutine(ROUTINE.id)).modality_locked).toBe(false)
    await stockCountService.updateRoutine(ROUTINE.id, { name: 'Novo nome' })
    expect((await stockCountService.setRoutineStatus(ROUTINE.id, 'paused')).status).toBe('paused')
    expect((await stockCountService.previewRoutine({ frequency: 'weekly', weekdays: [2], group_ids: [] })).next_dates).toHaveLength(3)
    await stockCountService.listExecutions({ search: '', origin: null, responsibleId: null, status: null, dateFrom: null, dateTo: null, page: 1, routineId: ROUTINE.id })

    expect(JSON.parse(mock.history.patch[0]!.data)).toEqual({ name: 'Novo nome' })
    expect(JSON.parse(mock.history.patch[1]!.data)).toEqual({ status: 'paused' })
    expect(mock.history.get[1]!.params).toEqual({ routine_id: ROUTINE.id, page: 1, page_size: 20 })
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

    await stockCountService.listExecutionItems(id, { groupId: GROUP_OPTIONS[0]!.id, status: 'pending', search: ' cerv ', page: 2, pageSize: 50 })
    await stockCountService.listExecutionItems(id, { groupId: null, status: null, search: '', page: 1, pageSize: 6 })
    const saved = await stockCountService.saveMeasurements(id, item.id, { version: 3, measurements: [{ quantity: '2', unit: 'un' }] })
    await stockCountService.startExecution(id)
    await stockCountService.submitExecution(id)
    await stockCountService.assignExecution(id, MARCOS.id)
    await stockCountService.cancelExecution(id, 'Contagem aberta por engano.')

    expect(mock.history.get[0]!.params).toEqual({ group_id: GROUP_OPTIONS[0]!.id, status: 'pending', search: 'cerv', page: 2, page_size: 50 })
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

  it('reads the result and writes the review actions', async () => {
    // Stock-Count 11 · case 06
    const id = executionDetail().id
    const itemId = RESULT_ITEMS[0]!.id
    mock.onGet(`/stock-count/executions/${id}/result`).reply(200, { success: true, ...page(RESULT_ITEMS) })
    mock.onPost(`/stock-count/executions/${id}/items/${itemId}/exclude`).reply(200, { success: true, data: executionItem({ status: 'excluded' }) })
    mock.onPost(`/stock-count/executions/${id}/items/${itemId}/recount`).reply(200, { success: true, data: executionItem() })
    mock.onPost(`/stock-count/executions/${id}/validate`).reply(200, { success: true, data: executionInProgress({ status: 'completed' }) })

    await stockCountService.getResult(id, { search: ' vodka ', groupId: GROUP_OPTIONS[1]!.id, divergence: 'shortage', page: 2 })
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

    expect(mock.history.get[0]!.params).toEqual({ search: 'vodka', group_id: GROUP_OPTIONS[1]!.id, divergence: 'shortage', page: 2, page_size: 20 })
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
    await stockCountService.createCorrection(id, { item_ids: [RESULT_ITEMS[0]!.id], modality: 'blind', instructions: null, start: false })

    expect(mock.history.get[0]!.params).toEqual({ page: 1, page_size: 50 })
    expect(JSON.parse(mock.history.post[0]!.data)).toEqual({ item_ids: [RESULT_ITEMS[0]!.id], modality: 'blind', instructions: null, start: false })
  })

  it('creates a late count of a closing with its responsible, modality and start (Stock-Count 32 §9)', async () => {
    const closing = executionDetail({ kind: 'closing' }).id
    mock.onPost(`/stock-count/executions/${closing}/late-counts`).reply(201, { success: true, data: executionDetail({ kind: 'late' }) })

    const created = await stockCountService.createLateCount(closing, { modality: 'blind', start: false })

    expect(created.kind).toBe('late')
    expect(JSON.parse(mock.history.post[0]!.data)).toEqual({ modality: 'blind', start: false })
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
    await stockCountService.readCountLabel(id, { code: 'L-0240', weight: '1.25', weight_unit: 'kg' })
    const labels = await stockCountService.listItemLabels(id, SEMI_ITEM.id)
    await stockCountService.removeItemLabel(id, SEMI_ITEM.id, ITEM_LABELS[0]!.portion_id)
    const pendings = await stockCountService.getPendings(id)
    mock.onGet(`/stock-count/executions/${id}/items`).replyOnce(200, { success: true, ...page([SEMI_ITEM], { total_pages: 2 }) })
    mock.onGet(`/stock-count/executions/${id}/items`).replyOnce(200, { success: true, ...page([SEMI_ITEM], { page: 2, total_pages: 2 }) })
    const all = await stockCountService.listAllExecutionItems(id)
    expect(all).toHaveLength(2)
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
})
