import MockAdapter from 'axios-mock-adapter'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { http } from '@/shared/api/client'
import { configureSession } from '@/shared/api/session'

import {
  importResult,
  ITEM_CHOPP,
  linkOf,
  manualLine,
  MISSING_DAYS,
  OVERLAP,
  pairingProduct,
  postingDetail,
  postingsPage,
  POSTINGS,
  preview,
  PRODUCT_OPTIONS,
  SUMMARY,
} from './fixtures'
import { salesService, toListParams } from './service'
import { toManualLines } from './utils'

describe('salesService', () => {
  let mock: MockAdapter

  beforeEach(() => {
    configureSession({ getAccessToken: () => 'token', refreshSession: () => Promise.reject(new Error('x')), onSessionExpired: () => {} })
    mock = new MockAdapter(http)
  })

  afterEach(() => {
    mock.restore()
    vi.restoreAllMocks()
  })

  it('sends the filters of the history as the API names them', async () => {
    // Sales 10 · case 05
    const query = { search: 'VD', status: 'reversed' as const, source: 'manual' as const, salesFrom: '2026-11-01', salesTo: '2026-11-30', page: 2 }
    mock.onGet('/sales/postings').reply(200, { success: true, ...postingsPage(POSTINGS) })

    const page = await salesService.listPostings(query)

    expect(mock.history.get[0]!.params).toEqual({
      status: 'reversed',
      source: 'manual',
      search: 'VD',
      sales_from: '2026-11-01',
      sales_to: '2026-11-30',
      page: 2,
      page_size: 20,
    })
    expect(page.data).toHaveLength(5)
    expect(toListParams({ search: '', status: null, source: null, salesFrom: null, salesTo: null, page: 1 })).toEqual({ page: 1, page_size: 20 })
  })

  it('reads the cards of a range of sales days and the missing days', async () => {
    // Sales 41 · case 03
    mock.onGet('/sales/postings/summary').reply(200, { success: true, data: SUMMARY })
    mock.onGet('/sales/missing-days').reply(200, { success: true, data: MISSING_DAYS })

    await salesService.getPostingsSummary({ from: '2026-11-01', to: '2026-11-30' })
    await salesService.getPostingsSummary({ from: null, to: null })
    const missing = await salesService.getMissingDays()

    expect(mock.history.get[0]!.params).toEqual({ sales_from: '2026-11-01', sales_to: '2026-11-30' })
    expect(mock.history.get[1]!.params).toEqual({})
    expect(missing).toEqual(MISSING_DAYS)
  })

  it('reads the status and saves the rhythm', async () => {
    mock.onGet('/sales/status').reply(200, {
      success: true,
      data: { posted_until: null, last_confirmed_at: null, rhythm: 'weekly', today: '2026-11-19', days_behind: null, overdue: false },
    })
    mock.onPatch('/sales/settings').reply(200, { success: true, data: { rhythm: 'monthly' } })

    expect((await salesService.getStatus()).posted_until).toBeNull()
    expect(await salesService.updateSettings('monthly')).toEqual({ rhythm: 'monthly' })
    expect(JSON.parse(mock.history.patch[0]!.data)).toEqual({ rhythm: 'monthly' })
  })

  it('sends the file as multipart, with a longer timeout', async () => {
    // Sales 11 · case 04 (D1): the JSON default of the client must not reach the FormData. The real
    // multipart body is checked in the browser (V1): jsdom's FormData is not the browser's.
    const post = vi.spyOn(http, 'post').mockResolvedValue({ data: { success: true, data: importResult() } })
    const upload = new File(['codigo;nome;quantidade'], 'curva.csv', { type: 'text/csv' })

    const result = await salesService.importFile(upload)

    const [url, body, config] = post.mock.calls[0]!
    expect(url).toBe('/sales/imports')
    expect(body).toBeInstanceOf(FormData)
    expect((body as FormData).get('file')).toBeInstanceOf(File)
    expect([...(body as FormData).keys()]).toEqual(['file'])
    expect(config).toEqual({ headers: { 'Content-Type': undefined }, timeout: 60_000 })
    expect(result.rows).toHaveLength(3)
  })

  it('sends every column of a mapping, empty to turn an optional one off', async () => {
    // Sales 11 · case 05 (revision 1: an empty field is "Nenhuma" in the backend)
    mock.onPost('/sales/imports').reply(200, { success: true, data: importResult() })
    const mapping = { code_column: 'codigo', name_column: 'nome', quantity_column: 'qtd', price_column: '', total_column: 'total' }

    await salesService.importFile(new File(['x'], 'curva.csv'), mapping)

    const body = mock.history.post[0]!.data as FormData
    expect(Object.fromEntries([...body.entries()].filter(([key]) => key !== 'file'))).toEqual(mapping)
  })

  it('checks a period', async () => {
    mock.onGet('/sales/periods/check').reply(200, { success: true, data: { overlaps: [OVERLAP] } })

    expect(await salesService.checkPeriod({ start: '2026-11-08', end: '2026-11-17' })).toEqual([OVERLAP])
    expect(mock.history.get[0]!.params).toEqual({ period_start: '2026-11-08', period_end: '2026-11-17' })
  })

  it('saves a link with the id of its kind only', async () => {
    // Sales 12 · case 06
    mock.onPost('/sales/links').reply(200, { success: true, data: linkOf(pairingProduct(), { target_kind: 'ignore' }) })

    await salesService.saveLink({ code: '001038', name: 'CHOPP', target_kind: 'resale_item', item_id: ITEM_CHOPP.id, mark_as_resale: true })
    await salesService.saveLink({ code: '2093', name: 'MORANGO', target_kind: 'ignore' })

    expect(JSON.parse(mock.history.post[0]!.data)).toEqual({
      code: '001038',
      name: 'CHOPP',
      target_kind: 'resale_item',
      item_id: ITEM_CHOPP.id,
      mark_as_resale: true,
    })
    expect(JSON.parse(mock.history.post[1]!.data)).toEqual({ code: '2093', name: 'MORANGO', target_kind: 'ignore' })
  })

  it('searches the targets and checks the answer', async () => {
    // Sales 12 · case 07
    mock.onGet('/sales/options/products').reply(200, { success: true, data: PRODUCT_OPTIONS })

    expect(await salesService.searchProductOptions('pizza')).toEqual(PRODUCT_OPTIONS)
    expect(mock.history.get[0]!.params).toEqual({ search: 'pizza' })
  })

  it('posts the review and the confirmation with the same body', async () => {
    // Sales 14 · case 08
    const body = { source: 'manual' as const, period_start: '2026-11-08', period_end: '2026-11-17', lines: toManualLines([manualLine()]) }
    const { reversal: _reversal, ...created } = postingDetail()
    mock.onPost('/sales/postings/preview').reply(200, { success: true, data: preview() })
    mock.onPost('/sales/postings').reply(201, { success: true, data: created })

    expect((await salesService.previewPosting(body)).summary.items).toBe(8)
    expect((await salesService.confirmPosting(body)).code).toBe('VD-2026-007')
    expect(JSON.parse(mock.history.post[0]!.data)).toEqual(body)
    expect(JSON.parse(mock.history.post[1]!.data)).toEqual(body)
  })

  it('reads a posting', async () => {
    // Sales 14 · case 09
    mock.onGet(`/sales/postings/${postingDetail().id}`).reply(200, { success: true, data: postingDetail() })
    expect((await salesService.getPosting(postingDetail().id)).consumption_value).toBe('18432.50')
  })

  it('cancels a posting with only the justification', async () => {
    // Sales 21 · case 12
    mock.onPost(`/sales/postings/${postingDetail().id}/reversal`).reply(200, { success: true, data: postingDetail({ status: 'reversed' }) })

    const reversed = await salesService.reversePosting(postingDetail().id, { reason: 'Arquivo do período errado' })

    expect(JSON.parse(mock.history.post[0]!.data)).toEqual({ reason: 'Arquivo do período errado' })
    expect(reversed.status).toBe('reversed')
    expect('listShortfalls' in salesService).toBe(false)
  })
})

describe('salesService: days without sales and repeated periods (Sales 29)', () => {
  let mock: MockAdapter

  beforeEach(() => {
    configureSession({ getAccessToken: () => 'token', refreshSession: () => Promise.reject(new Error('x')), onSessionExpired: () => {} })
    mock = new MockAdapter(http)
  })

  afterEach(() => mock.restore())

  it('lists, marks and unmarks days', async () => {
    // Sales 29 · case 05
    const days = [{ day: '2026-11-10', created_at: '2026-11-11T09:00:00-03:00', created_by_name: 'Rafael Souza' }]
    mock.onGet('/sales/closed-days').reply(200, { success: true, data: days })
    mock.onPost('/sales/closed-days').reply(201, { success: true, data: days })
    mock.onDelete('/sales/closed-days/2026-11-10').reply(204)

    expect(await salesService.listClosedDays('2025-11-19', '2026-11-18')).toEqual(days)
    expect(await salesService.markClosedDays('2026-11-10', '2026-11-10')).toEqual(days)
    await salesService.unmarkClosedDay('2026-11-10')

    expect(mock.history.get[0]!.params).toEqual({ start: '2025-11-19', end: '2026-11-18' })
    expect(JSON.parse(mock.history.post[0]!.data)).toEqual({ start: '2026-11-10', end: '2026-11-10' })
    expect(mock.history.delete).toHaveLength(1)
  })

  it('declares the postings that are other sales', async () => {
    const detail = postingDetail()
    mock.onPost(`/sales/postings/${detail.id}/overlap-confirmation`).reply(200, { success: true, data: detail })

    expect((await salesService.confirmOverlap(detail.id, [OVERLAP.posting_id])).id).toBe(detail.id)
    expect(JSON.parse(mock.history.post[0]!.data)).toEqual({ posting_ids: [OVERLAP.posting_id] })
  })

  it('reads a review and a detail of an older API, without the new fields', async () => {
    // Sales 29 · case 06 (D5): the deploys are not at the same instant
    const { closed_days: _days, overlaps_total: _total, ...olderPreview } = preview()
    const { pending_overlaps: _pending, pending_overlaps_total: _count, ...olderDetail } = postingDetail()
    mock.onPost('/sales/postings/preview').reply(200, { success: true, data: olderPreview })
    mock.onGet(`/sales/postings/${olderDetail.id}`).reply(200, { success: true, data: olderDetail })

    const review = await salesService.previewPosting({ source: 'manual', period_start: '2026-11-09', period_end: '2026-11-09', lines: [] })
    const read = await salesService.getPosting(olderDetail.id)

    expect([review.closed_days, review.overlaps_total]).toEqual([[], 0])
    expect([read.pending_overlaps, read.pending_overlaps_total]).toEqual([[], 0])
  })
})
