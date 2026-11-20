import MockAdapter from 'axios-mock-adapter'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { http } from '@/shared/api/client'
import { configureSession } from '@/shared/api/session'

import { importResult, ITEM_CHOPP, linkOf, manualLine, OVERLAP, pairingProduct, postingDetail, postingsPage, POSTINGS, preview, PRODUCT_OPTIONS, shortfall } from './fixtures'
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
    const query = { search: 'VD', status: 'reversed' as const, source: 'manual' as const, confirmedFrom: '2026-11-01T00:00:00.000Z', page: 2 }
    mock.onGet('/sales/postings').reply(200, { success: true, ...postingsPage(POSTINGS) })

    const page = await salesService.listPostings(query)

    expect(mock.history.get[0]!.params).toEqual({
      status: 'reversed',
      source: 'manual',
      search: 'VD',
      confirmed_from: '2026-11-01T00:00:00.000Z',
      page: 2,
      page_size: 20,
    })
    expect(page.data).toHaveLength(5)
    expect(toListParams({ search: '', status: null, source: null, confirmedFrom: null, page: 1 })).toEqual({ page: 1, page_size: 20 })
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
    const { reversal: _reversal, resolutions: _resolutions, ...created } = postingDetail()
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
    expect((await salesService.getPosting(postingDetail().id)).shortfalls_pending).toBe(3)
  })

  it('lists the shortfalls with the filters and resolves one item', async () => {
    // Sales 15 · case 06
    mock.onGet('/sales/shortfalls').reply(200, { success: true, data: [shortfall()], meta: { page: 2, page_size: 20, total_items: 21, total_pages: 2 } })
    mock.onPost('/sales/shortfalls/resolve').reply(200, {
      success: true,
      data: { item_id: shortfall().item_id, name: 'Frango (peito)', unit: 'kg', resolved: '2.300', total_value: '71.76', still_pending: '0.000', postings: [] },
    })

    const page = await salesService.listShortfalls({ search: ' farinha ', reason: 'ONLY_EXPIRED', page: 2 })
    await salesService.resolveShortfall(shortfall().item_id)

    expect(mock.history.get[0]!.params).toEqual({ page: 2, page_size: 20, search: 'farinha', reason: 'ONLY_EXPIRED' })
    expect(page.data).toHaveLength(1)
    expect(JSON.parse(mock.history.post[0]!.data)).toEqual({ item_id: shortfall().item_id })
  })

  it('reverses a posting with the password and the justification, without logging the password', async () => {
    // Sales 15 · case 07
    const log = vi.spyOn(console, 'log')
    const info = vi.spyOn(console, 'info')
    mock.onPost(`/sales/postings/${postingDetail().id}/reversal`).reply(200, { success: true, data: postingDetail({ status: 'reversed' }) })

    const reversed = await salesService.reversePosting(postingDetail().id, { password: ' s3nha ', reason: 'Arquivo do período errado' })

    expect(JSON.parse(mock.history.post[0]!.data)).toEqual({ password: ' s3nha ', reason: 'Arquivo do período errado' })
    expect(reversed.status).toBe('reversed')
    expect([...log.mock.calls, ...info.mock.calls].flat().join(' ')).not.toContain('s3nha')
  })
})
