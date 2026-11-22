import { describe, expect, it } from 'vitest'

import { importResult, MANUAL_OPTIONS, manualLine, pairingProduct, pairingProducts, postingItem, POSTINGS, posting, previewItem, previewItems, shortfall, shortfallPosting } from './fixtures'
import type { PairingProduct } from './types'
import {
  addDays,
  computeCounts,
  computeCoverage,
  groupProducts,
  ignoredShare,
  matchesSearch,
  daysAgoLabel,
  formatFileSize,
  localDay,
  overlapDays,
  periodDays,
  suggestPeriod,
  formatDateTime,
  formatDay,
  formatPercent,
  formatPeriod,
  formatShortPeriod,
  originLabel,
  periodStart,
  shortfallLabel,
  countFilled,
  filledLabel,
  isAdded,
  missingQuantity,
  optionSubtitle,
  toManualLines,
  typeLabel,
  balanceBefore,
  buildPostingRequest,
  formatDateAt,
  formatQuantity,
  itemSituation,
  lotLabel,
  lowCount,
  postingShortfallText,
  problemCount,
  shortfallText,
  afterBalance,
  coverageNote,
  distribute,
  reasonLabel,
} from './utils'

describe('sales utils', () => {
  it('writes periods, days and instants as the frame', () => {
    // Sales 10 · case 03
    expect(formatPeriod('2026-11-03', '2026-11-09')).toBe('03/11 a 09/11/2026')
    expect(formatPeriod('2025-12-29', '2026-01-04')).toBe('29/12/2025 a 04/01/2026')
    expect(formatShortPeriod('2026-11-03', '2026-11-09')).toBe('03/11 a 09/11')
    expect(formatDay('2026-11-09')).toBe('09/11/2026')
    expect(formatDateTime('2026-11-10T12:12:00Z')).toMatch(/^10\/11\/2026 · \d{2}:12$/)
  })

  it('rounds percentages to whole numbers', () => {
    // Sales 10 · case 03 (D6)
    expect(formatPercent('92.0')).toBe('92%')
    expect(formatPercent('88.4')).toBe('88%')
    expect(formatPercent('99.5')).toBe('100%')
    expect(formatPercent(null)).toBe('—')
  })

  it('names the origin and the shortfalls of a line', () => {
    // Sales 10 · case 03
    expect(POSTINGS.map(originLabel).slice(0, 3)).toEqual(['Excel · 169 produtos', 'CSV · 171 produtos', 'Manual · 12 itens'])
    expect(originLabel(posting({ source: 'manual', file_format: null, products_count: 1 }))).toBe('Manual · 1 item')
    expect(originLabel(posting({ file_format: 'csv', products_count: 1 }))).toBe('CSV · 1 produto')
    expect(shortfallLabel(3)).toBe('3 com divergência')
    expect(shortfallLabel(0)).toBe('sem divergência')
    expect(daysAgoLabel(1)).toBe('há 1 dia')
    expect(daysAgoLabel(9)).toBe('há 9 dias')
  })

  it('turns a period of the filter into its first instant, in UTC', () => {
    const now = new Date('2026-11-19T15:30:00Z')

    expect(periodStart(null, now)).toBeNull()
    expect(periodStart('mes', now)).toBe('2026-11-01T00:00:00.000Z')
    expect(periodStart('30-dias', now)).toBe('2026-10-20T00:00:00.000Z')
    expect(periodStart('90-dias', now)).toBe('2026-08-21T00:00:00.000Z')
  })
})

describe('upload and period utils (Sales 11)', () => {
  it('suggests the period from the day after the last posting until yesterday', () => {
    // Sales 11 · case 06
    expect(suggestPeriod('2026-11-09', '2026-11-18')).toEqual({ start: '2026-11-10', end: '2026-11-17' })
    expect(suggestPeriod(null, '2026-11-18')).toBeNull()
    expect(suggestPeriod('2026-11-17', '2026-11-18')).toEqual({ start: '2026-11-17', end: '2026-11-17' })
  })

  it('counts both days of a period', () => {
    // Sales 11 · case 07
    expect(periodDays('2026-11-08', '2026-11-17')).toBe('10 dias')
    expect(periodDays('2026-11-08', '2026-11-08')).toBe('1 dia')
  })

  it('writes the days shared with a posting', () => {
    // Sales 11 · case 08
    const period = { start: '2026-11-08', end: '2026-11-17' }
    expect(overlapDays(period, { period_start: '2026-11-03', period_end: '2026-11-09' })).toBe('08/11 e 09/11')
    expect(overlapDays(period, { period_start: '2026-11-10', period_end: '2026-11-10' })).toBe('10/11')
    expect(overlapDays(period, { period_start: '2026-11-01', period_end: '2026-11-20' })).toBe('de 08/11 a 17/11')
  })

  it('writes the file size as the frame', () => {
    // Sales 11 · case 09
    expect(formatFileSize(14336)).toBe('14 KB')
    expect(formatFileSize(1258291)).toBe('1,2 MB')
  })

  it('takes the day of the browser, and tomorrow', () => {
    const now = new Date(2026, 10, 18, 23, 30)
    expect(localDay(now)).toBe('2026-11-18')
    expect(addDays('2026-11-30', 1)).toBe('2026-12-01')
  })
})

describe('pairing utils (Sales 12)', () => {
  const product = (status: PairingProduct['status'], quantity: string, revenue: string | null) =>
    pairingProduct({ code: `${status}-${quantity}`, key: `${status}-${quantity}`, status, quantity, revenue, unit_price: null, no_value: revenue === null })

  it('computes the coverage as the backend: revenue only over the rows that have it', () => {
    // Sales 12 · case 02 (the numbers of Sales 03 · case 07)
    const coverage = computeCoverage([
      product('linked', '10.000', '100.00'),
      product('pending', '10.000', '100.00'),
      product('linked', '1.000', null),
    ])

    expect(coverage.revenue).toEqual({ covered: '100.00', total: '200.00', percent: '50.0' })
    expect(coverage.units).toEqual({ covered: '11.000', total: '21.000', percent: '52.4' })
    expect(computeCoverage([product('pending', '1.000', null)]).revenue.percent).toBeNull()
  })

  it('counts by status and sums the ignored revenue', () => {
    // Sales 12 · case 03
    const products = [product('linked', '1.000', '8510.00'), product('ignored', '2.000', '740.00'), product('pending', '1.000', '0.00')]

    expect(computeCounts(products)).toEqual({ total: 3, linked: 1, ignored: 1, suggested: 0, pending: 1 })
    expect(ignoredShare(products)).toEqual({ value: 'R$ 740,00', percent: '8%' })
  })

  it('puts the products without value first, keeping the order of the backend', () => {
    // Sales 12 · case 04
    const noValue = pairingProducts().find((item) => item.no_value)!
    const rest = pairingProducts().filter((item) => !item.no_value)
    const groups = groupProducts([rest[0]!, noValue, rest[1]!])

    expect(groups.map((item) => [item.group, item.product.name])).toEqual([
      ['no-value', noValue.name],
      ['top-sellers', rest[0]!.name],
      [null, rest[1]!.name],
    ])
  })

  it('puts the suggested rows first when asked: high recipes, then review, then ignore', () => {
    // Sales 17 · case 05
    const ignore = pairingProduct({ key: 'I', name: 'IGNORE', status: 'suggested', suggestion: { kind: 'ignore', recipe: null, similarity: null, confidence: 'high', reason: 'PLACEHOLDER_PRICE' } })
    const review = pairingProduct({ key: 'R', name: 'REVIEW', status: 'suggested', suggestion: { kind: 'recipe', recipe: null, similarity: '0.500', confidence: 'review', reason: 'SIMILAR_NAME' } })
    const high = pairingProduct({ key: 'H', name: 'HIGH', no_value: true, status: 'suggested', suggestion: { kind: 'recipe', recipe: null, similarity: '0.900', confidence: 'high', reason: 'SIMILAR_NAME' } })
    const noValue = pairingProduct({ key: 'N', name: 'NO VALUE', no_value: true })
    const seller = pairingProduct({ key: 'S', name: 'SELLER' })

    const groups = groupProducts([noValue, ignore, seller, review, high], { suggestedFirst: true })

    expect(groups.map((item) => [item.group, item.product.name])).toEqual([
      ['suggested', 'HIGH'],
      [null, 'REVIEW'],
      [null, 'IGNORE'],
      ['no-value', 'NO VALUE'],
      ['top-sellers', 'SELLER'],
    ])
  })

  it('finds by name or code, without accents or case', () => {
    // Sales 12 · case 05
    const calabresa = pairingProduct({ name: 'CALABRESA G', code: '774' })
    const pao = pairingProduct({ name: 'Pão de Queijo', code: '12' })

    expect(matchesSearch(calabresa, 'calabresa')).toBe(true)
    expect(matchesSearch(calabresa, '774')).toBe(true)
    expect(matchesSearch(pao, 'pao de')).toBe(true)
    expect(matchesSearch(pao, 'pizza')).toBe(false)
    expect(matchesSearch(pao, '  ')).toBe(true)
  })
})

describe('manual entry utils (Sales 13)', () => {
  it('writes the subtitle of each group and the type label', () => {
    // Sales 13 · case 03
    expect(optionSubtitle(MANUAL_OPTIONS.recipes[0]!)).toBe('REC-051 · Frutos do mar')
    expect(optionSubtitle(MANUAL_OPTIONS.resale_items[0]!)).toBe('Insumo · Bebidas')
    expect(optionSubtitle(MANUAL_OPTIONS.unmarked_items[0]!)).toBe('Insumo · Bebidas · não marcado como revenda')
    expect(typeLabel('recipe')).toBe('PRATO')
    expect(typeLabel('resale_item')).toBe('REVENDA')
  })

  it('counts the lines with and without a quantity', () => {
    // Sales 13 · case 04
    const lines = [manualLine(), manualLine({ id: 'b', quantity: null }), manualLine({ id: 'c', quantity: '0.000' }), manualLine({ id: 'd', quantity: '' })]
    expect(countFilled(lines)).toBe(1)
    expect(missingQuantity(lines)).toBe(2)
    expect(filledLabel(1)).toBe('1 item com quantidade')
    expect(filledLabel(5)).toBe('5 itens com quantidade')
    expect(isAdded(lines, 'recipe', 'b')).toBe(true)
    expect(isAdded(lines, 'resale_item', 'b')).toBe(false)
  })

  it('builds the manual lines of the request', () => {
    const lines = [manualLine({ quantity: '6.500' }), manualLine({ kind: 'resale_item', id: 'i1', quantity: '10,5' })]
    expect(toManualLines(lines)).toEqual([
      { target_kind: 'recipe', recipe_id: lines[0]!.id, quantity: '6.500' },
      { target_kind: 'resale_item', item_id: 'i1', quantity: '10.5' },
    ])
  })
})

describe('review and result utils (Sales 14)', () => {
  const period = { start: '2026-11-08', end: '2026-11-17' }

  it('builds the PostingRequest of a file and of the manual entry', () => {
    // Sales 14 · case 02
    const imported = importResult()
    const file = buildPostingRequest({ source: 'file', period, imported, manualLines: [] })
    expect(file).toMatchObject({ source: 'file', period_start: '2026-11-08', period_end: '2026-11-17' })
    expect(file && 'file' in file ? file.file : null).toEqual({
      name: imported.file.name,
      size: imported.file.size,
      sha256: imported.file.sha256,
      uploaded_at: imported.file.uploaded_at,
    })
    expect(file && 'rows' in file ? file.rows[0] : null).toEqual({
      code: imported.rows[0]!.code,
      name: imported.rows[0]!.name,
      quantity: imported.rows[0]!.quantity,
      unit_price: imported.rows[0]!.unit_price,
      revenue: imported.rows[0]!.revenue,
    })

    const manual = buildPostingRequest({ source: 'manual', period, imported: null, manualLines: [manualLine()] })
    expect(manual).toEqual({
      source: 'manual',
      period_start: '2026-11-08',
      period_end: '2026-11-17',
      lines: [{ target_kind: 'recipe', recipe_id: manualLine().id, quantity: '6.500' }],
    })
    expect(buildPostingRequest({ source: 'manual', period: null, imported: null, manualLines: [manualLine()] })).toBeNull()
  })

  it('adds back what goes out for the balance before', () => {
    // Sales 14 · case 03
    expect(formatQuantity(balanceBefore(previewItem()), 'kg')).toBe('6,4 kg')
  })

  it('tells the situation of each item', () => {
    // Sales 14 · case 04
    const [shortfall, low, expired] = previewItems()
    expect(itemSituation(shortfall!)).toBe('shortfall')
    expect(itemSituation(expired!)).toBe('only_expired')
    expect(itemSituation(low!)).toBe('below_minimum')
    expect(itemSituation(previewItems()[6]!)).toBe('posted')
    expect(itemSituation(postingItem({ below_minimum: true }))).toBe('below_minimum')
  })

  it('counts the problems and the low ones', () => {
    // Sales 14 · case 05
    expect(problemCount(previewItems())).toBe(6)
    expect(lowCount(previewItems())).toBe(3)
    const many = [
      ...Array.from({ length: 3 }, (_, index) => previewItem({ item_id: `s${index}` })),
      ...Array.from({ length: 5 }, (_, index) => previewItem({ item_id: `b${index}`, shortfall: '0.000', reason: null })),
    ]
    expect(problemCount(many)).toBe(8)
    expect(lowCount(many)).toBe(5)
  })

  it('writes quantities with a comma and a real minus', () => {
    // Sales 14 · case 06
    expect(formatQuantity('-8.7', 'kg')).toBe('−8,7 kg')
    expect(formatQuantity('0', 'l')).toBe('0 L')
    expect(formatQuantity('6.4', 'kg')).toBe('6,4 kg')
    expect(shortfallText(previewItem())).toBe('faltam 2,3 kg')
    expect(shortfallText(previewItem(), 'result')).toBe('faltaram 2,3 kg')
    expect(shortfallText(previewItem({ reason: 'ONLY_EXPIRED' }))).toBe('só havia lote vencido')
    expect(postingShortfallText(postingItem({ shortfall: '2.300', resolved: '1.500' }))).toBe('faltam 0,8 kg ainda')
    expect(postingShortfallText(postingItem({ shortfall: '2.300', resolved: '2.300' }))).toBe('resolvida')
  })

  it('names the lot of a semi-prepared item', () => {
    // Sales 14 · case 07
    const now = new Date(2026, 10, 18, 12)
    const lot = (code: string | null, expires: Date | null) => ({ lot_id: null, code, expires_at: expires?.toISOString() ?? null, quantity: '1.000' })
    expect(lotLabel([lot('OP-2026-084', new Date(2026, 10, 20, 12))], now)).toBe('lote OP-2026-084 (vence 20/11)')
    expect(lotLabel([lot('OP-2026-071', new Date(2026, 10, 1, 12))], now)).toBe('lote OP-2026-071 vencido')
    expect(lotLabel([lot(null, null)], now)).toBe('Sem lote')
    expect(lotLabel([], now)).toBe('Sem lote')
    expect(formatDateAt(new Date(2026, 10, 10, 9, 12).toISOString())).toBe('10/11/2026 às 09:12')
  })
})

describe('shortfall utils (Sales 15)', () => {
  const two = shortfall({
    pending: '1.700',
    coverable: '1.500',
    postings: [shortfallPosting({ code: 'VD-001', pending: '1.200' }), shortfallPosting({ code: 'VD-002', pending: '0.500' })],
  })

  it('shares the write-off from the oldest posting', () => {
    // Sales 15 · case 03
    expect(distribute(two).map(({ posting, writeOff, remains }) => [posting.code, writeOff, remains])).toEqual([
      ['VD-001', '1.200', '0.000'],
      ['VD-002', '0.300', '0.200'],
    ])
  })

  it('stops at the first posting not fully covered', () => {
    // Sales 15 · case 04
    expect(distribute({ ...two, coverable: '1.000' }).map(({ writeOff }) => writeOff)).toEqual(['1.000', '0.000'])
  })

  it('writes the partial note, the balance after and the reasons', () => {
    // Sales 15 · case 05
    expect(coverageNote(shortfall({ coverable: '1.500' }))).toBe('Cobre 1,5 kg dos 2,3 kg')
    expect(coverageNote(shortfall())).toBeNull()
    expect(coverageNote(shortfall({ coverable: '0.000' }))).toBeNull()
    expect(afterBalance(shortfall())).toBe('7.700')
    expect([reasonLabel('NO_STOCK'), reasonLabel('ONLY_EXPIRED'), reasonLabel('MIXED')]).toEqual(['SEM SALDO', 'SÓ LOTE VENCIDO', 'VÁRIOS MOTIVOS'])
  })
})
