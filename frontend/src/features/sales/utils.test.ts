import { describe, expect, it } from 'vitest'

import { importResult, MANUAL_OPTIONS, manualLine, pairingProduct, pairingProducts, posting, postingItem, POSTINGS, previewItem, previewItems, RESALE_ITEM_ID, RESALE_SUGGESTION } from './fixtures'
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
  overlapDays,
  periodDays,
  suggestPeriod,
  formatDateTime,
  formatDay,
  formatPercent,
  formatPeriod,
  originLabel,
  rangeTitle,
  averagePrice,
  salesRange,
  isAdded,
  optionSubtitle,
  toManualLines,
  productRows,
  formatWeekday,
  operationalToday,
  typeLabel,
  buildPostingRequest,
  formatDateAt,
  filterExpectedItems,
  formatQuantity,
  formatUnitCost,
  barPeriod,
  postingBarStatus,
  type PostingBarState,
  countLinkSuggestions,
  hasNoCost,
  shareOfTotal,
  sortByValue,
  toConsumptionRows,
  itemKindOf,
  itemSubtitle,
  resaleItemIds,
} from './utils'

describe('sales utils', () => {
  it('writes periods, days and instants as the frame', () => {
    // Sales 10 · case 03
    expect(formatPeriod('2026-11-03', '2026-11-09')).toBe('03/11 a 09/11/2026')
    expect(formatPeriod('2025-12-29', '2026-01-04')).toBe('29/12/2025 a 04/01/2026')
    // One day is written once (Sales 37 §8.7)
    expect(formatPeriod('2026-12-30', '2026-12-30')).toBe('30/12/2026')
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

  it('names the origin of a line', () => {
    // Sales 10 · case 03
    expect(POSTINGS.map(originLabel).slice(0, 3)).toEqual(['Excel · 169 produtos', 'CSV · 171 produtos', 'Manual · 12 itens'])
    expect(originLabel(posting({ source: 'manual', file_format: null, products_count: 1 }))).toBe('Manual · 1 item')
    expect(originLabel(posting({ file_format: 'csv', products_count: 1 }))).toBe('CSV · 1 produto')
    expect(daysAgoLabel(1)).toBe('há 1 dia')
    expect(daysAgoLabel(9)).toBe('há 9 dias')
  })

  it('turns each option of the period filter into the sales days it covers', () => {
    // Sales 41 · case 01
    const today = '2026-12-31'
    expect(salesRange(null, today)).toEqual({ from: null, to: null })
    expect(salesRange('mes', today)).toEqual({ from: '2026-12-01', to: today })
    expect(salesRange('mes-passado', today)).toEqual({ from: '2026-11-01', to: '2026-11-30' })
    expect(salesRange('30-dias', today)).toEqual({ from: '2026-12-02', to: today })
    expect(salesRange('90-dias', today)).toEqual({ from: '2026-10-03', to: today })
    // January: the month before is of the year before
    expect(salesRange('mes-passado', '2027-01-05')).toEqual({ from: '2026-12-01', to: '2026-12-31' })
    // 1 a.m. of the 1st is still the last day of the month before (operational day)
    const earlyHours = operationalToday(new Date('2026-12-01T01:00:00-03:00'))
    expect(salesRange('mes', earlyHours)).toEqual({ from: '2026-11-01', to: '2026-11-30' })
  })

  it('names the range the cards speak of', () => {
    // Sales 41 · case 07
    expect(rangeTitle(null, { from: null, to: null })).toBe('Todas as vendas lançadas')
    expect(rangeTitle('mes', { from: '2026-12-01', to: '2026-12-31' })).toBe('Vendas de dezembro/2026')
    expect(rangeTitle('mes-passado', { from: '2026-11-01', to: '2026-11-30' })).toBe('Vendas de novembro/2026')
    expect(rangeTitle('30-dias', { from: '2026-12-02', to: '2026-12-31' })).toBe('Vendas de 02/12 a 31/12/2026')
    expect(rangeTitle('90-dias', { from: '2025-11-20', to: '2026-02-17' })).toBe('Vendas de 20/11/2025 a 17/02/2026')
  })
})

describe('upload and period utils (Sales 11)', () => {
  it('suggests from the first open day after the last posting until yesterday', () => {
    // Sales 11 · case 06; Sales 37 · case 02
    const none = new Set<string>()
    expect(suggestPeriod('2026-11-09', none, '2026-11-18')).toEqual({ start: '2026-11-10', end: '2026-11-17' })
    expect(suggestPeriod('2026-11-16', none, '2026-11-18')).toEqual({ start: '2026-11-17', end: '2026-11-17' })
    // Everything posted until yesterday, or nothing posted yet: no suggestion (decision 251)
    expect(suggestPeriod('2026-11-17', none, '2026-11-18')).toBeNull()
    expect(suggestPeriod(null, none, '2026-11-18')).toBeNull()
  })

  it('skips the marked days at both ends, not in the middle', () => {
    // Sales 37 · case 02
    const marked = new Set(['2026-11-10', '2026-11-13', '2026-11-17'])
    expect(suggestPeriod('2026-11-09', marked, '2026-11-18')).toEqual({ start: '2026-11-11', end: '2026-11-16' })
    const all = new Set(['2026-11-16', '2026-11-17'])
    expect(suggestPeriod('2026-11-15', all, '2026-11-18')).toBeNull()
  })

  it('stops at 92 days', () => {
    // Sales 37 · case 02
    expect(suggestPeriod('2026-01-01', new Set(), '2026-12-31')).toEqual({ start: '2026-01-02', end: '2026-04-03' })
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

  it('adds days across the months', () => {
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
    const ignore = pairingProduct({ key: 'I', name: 'IGNORE', status: 'suggested', suggestion: { kind: 'ignore', recipe: null, item: null, similarity: null, confidence: 'high', reason: 'PLACEHOLDER_PRICE' } })
    const review = pairingProduct({ key: 'R', name: 'REVIEW', status: 'suggested', suggestion: { kind: 'recipe', recipe: null, item: null, similarity: '0.500', confidence: 'review', reason: 'SIMILAR_NAME' } })
    const high = pairingProduct({ key: 'H', name: 'HIGH', no_value: true, status: 'suggested', suggestion: { kind: 'recipe', recipe: null, item: null, similarity: '0.900', confidence: 'high', reason: 'SIMILAR_NAME' } })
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

  it('says whether a destination was already added', () => {
    // Sales 13 · case 04
    const lines = [manualLine(), manualLine({ id: 'b', quantity: null })]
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

  it('writes quantities with a comma and a real minus', () => {
    // Sales 14 · case 06
    expect(formatQuantity('-8.7', 'kg')).toBe('−8,7 kg')
    expect(formatQuantity('0', 'l')).toBe('0 L')
    expect(formatQuantity('6.4', 'kg')).toBe('6,4 kg')
  })

  it('writes the date and hour of a posting', () => {
    expect(formatDateAt(new Date(2026, 10, 10, 9, 12).toISOString())).toBe('10/11/2026 às 09:12')
  })
})

describe('expected consumption utils (Sales 21)', () => {
  it('names the kind of an item: raw, resale or semi-prepared', () => {
    // Sales 21 · cases 7 and 10
    expect(itemSubtitle(previewItem(), false)).toBe('Proteínas · comprado')
    expect(itemSubtitle(previewItem({ category: 'Bebidas' }), true)).toBe('Bebidas · revenda')
    expect(itemSubtitle(previewItem({ kind: 'semi_prepared' }), true)).toBe('Produzido')
    expect([itemKindOf(previewItem(), false), itemKindOf(previewItem(), true), itemKindOf(previewItem({ kind: 'semi_prepared' }), false)]).toEqual([
      'raw',
      'resale',
      'semi_prepared',
    ])
  })

  it('filters by name, without accents or case, and by kind', () => {
    // Sales 21 · case 7 (D5)
    const items = previewItems()
    const resale = (item: { item_id: string }) => item.item_id === RESALE_ITEM_ID
    expect(filterExpectedItems(items, { search: 'MUCARELA', kind: null }, resale).map((item) => item.name)).toEqual(['Queijo muçarela'])
    expect(filterExpectedItems(items, { search: '', kind: 'resale' }, resale).map((item) => item.name)).toEqual(['Chopp claro 350 ml'])
    expect(filterExpectedItems(items, { search: 'molho', kind: 'semi_prepared' }, resale)).toHaveLength(2)
    expect(filterExpectedItems(items, { search: '  ', kind: null }, resale)).toHaveLength(items.length)
  })

  it('writes the average cost by unit, or "—"', () => {
    // Sales 21 §9
    expect(formatUnitCost('25.0000', 'kg')).toBe('R$ 25,00 / kg')
    expect(formatUnitCost('32', 'l')).toBe('R$ 32,00 / L')
    expect(formatUnitCost(null, 'un')).toBe('—')
  })

  it('takes the resale items from the pairing and from the manual entry', () => {
    // Sales 21 §9
    const chopp = pairingProduct({ code: '2001', key: '2001', status: 'linked' })
    chopp.link = {
      id: '4c5d6e7f-8091-4aab-9c2d-3e4f5a6b7c01',
      code: '2001',
      key: '2001',
      name: 'CHOPP',
      target_kind: 'resale_item',
      recipe: null,
      item: { id: RESALE_ITEM_ID, name: 'Chopp claro 350 ml', unit: 'un', is_active: true },
      warning: null,
    }
    const manual = manualLine({ kind: 'resale_item', id: 'f0000000-0000-4000-8000-000000000001' })

    expect([...resaleItemIds({ pairing: [chopp, pairingProduct()], manualLines: [manual, manualLine()] })]).toEqual([
      RESALE_ITEM_ID,
      'f0000000-0000-4000-8000-000000000001',
    ])
  })
})

describe('revenue and operational day utils (Sales 29)', () => {
  const period = { start: '2026-11-09', end: '2026-11-15' }
  const manual = (manualRevenue: string | null) =>
    buildPostingRequest({ source: 'manual', period, imported: null, manualLines: [manualLine()], manualRevenue })!

  it('sends the total of the manual entry only when filled', () => {
    // Sales 29 · case 01
    expect(manual('2800.00')).toMatchObject({ source: 'manual', revenue: '2800.00' })
    for (const blank of [null, '', '  ']) expect(manual(blank)).not.toHaveProperty('revenue')
    const file = buildPostingRequest({ source: 'file', period, imported: importResult(), manualLines: [], manualRevenue: '10.00' })!
    expect(file).not.toHaveProperty('revenue')
  })

  it('reads today as the operational day of São Paulo, which turns at 4 a.m.', () => {
    // Sales 29 · case 02 (count decision 131)
    expect(operationalToday(new Date('2026-11-20T03:00:00-03:00'))).toBe('2026-11-19')
    expect(operationalToday(new Date('2026-11-20T05:00:00-03:00'))).toBe('2026-11-20')
  })

  it('writes a day with its weekday', () => {
    expect([formatWeekday('2026-11-10'), formatWeekday('2026-11-14')]).toEqual(['Ter', 'Sáb'])
  })
})

describe('productRows (Sales 32 §7)', () => {
  it('sends value_unread only on the rows with a value that was not read', () => {
    // Sales 32 · case 09
    const result = importResult()
    result.rows[0]!.unread_value = '1.200'

    const rows = productRows(result)

    expect(rows[0]).toHaveProperty('value_unread', true)
    expect(rows[1]).not.toHaveProperty('value_unread')
    expect(rows[2]).not.toHaveProperty('value_unread')
  })
})

describe('toConsumptionRows', () => {
  it('reads the review, with the resale deduced from the draft, and the stored posting', () => {
    // Sales 36 · case 12
    const [fromReview] = toConsumptionRows([previewItem({ item_id: 'x' })], new Set(['x']))
    const [fromPosting] = toConsumptionRows([postingItem({ is_resale: true })])

    expect(fromReview).toMatchObject({ id: 'x', isResale: true, quantity: '8.700', value: '217.50', unitCost: '25.0000' })
    expect(fromPosting).toMatchObject({ isResale: true, quantity: '8.700', value: '217.50' })
    expect('unitCost' in fromPosting!).toBe(false)
  })

  it('orders by value then name, and tells a line without cost', () => {
    // Sales 36 · cases 08 and 09
    const rows = toConsumptionRows([
      previewItem({ name: 'B', total_value: '10.00' }),
      previewItem({ name: 'A', total_value: '10.00' }),
      previewItem({ name: 'C', total_value: '200.00' }),
    ])

    expect(sortByValue(rows).map((row) => row.name)).toEqual(['C', 'A', 'B'])
    expect(shareOfTotal('10.00', '220.00')).toBe('4,5% do total')
    expect(shareOfTotal('0.00', '0.00')).toBe('—')
    expect(hasNoCost(toConsumptionRows([previewItem({ unit_cost: null })])[0]!)).toBe(true)
    expect(hasNoCost(toConsumptionRows([previewItem({ total_value: '0.00' })])[0]!)).toBe(false)
    expect(hasNoCost(toConsumptionRows([postingItem({ total_value: '0.00' })])[0]!)).toBe(true)
  })
})

describe('countLinkSuggestions', () => {
  it('counts the suggested dishes and resale items, not the ignores', () => {
    // Sales 34: a resale item suggestion is dropped by ignoring as a dish one is
    const products = [
      pairingProduct({ suggestion: RESALE_SUGGESTION }),
      pairingProduct({ suggestion: { ...RESALE_SUGGESTION, kind: 'ignore', item: null } }),
      pairingProduct(),
    ]

    expect(countLinkSuggestions(products)).toBe(1)
  })
})

describe('the action bar of the posting (Sales 37 §8.7)', () => {
  const period = { start: '2026-12-21', end: '2026-12-30' }
  const state = (changes: Partial<PostingBarState> = {}): PostingBarState => ({
    manual: false,
    hasContent: true,
    question: null,
    period,
    allIgnored: false,
    missingQuantities: 0,
    pending: 0,
    revenue: '6265.09',
    lines: 0,
    sending: false,
    ...changes,
  })

  it('says the first thing that keeps the report from being posted', () => {
    // Sales 37 · case 03
    const rows: [Partial<PostingBarState>, string][] = [
      [{ hasContent: false }, 'Envie o relatório para começar.'],
      [{ hasContent: false, manual: true }, 'Adicione os itens vendidos.'],
      [{ question: 'Valor', period: null }, 'Responda o que a coluna “Valor” traz.'],
      [{ period: null, allIgnored: true }, 'Informe o período das vendas.'],
      [{ allIgnored: true, pending: 2 }, 'Todos os produtos estão em Ignorar: não há o que lançar.'],
      [{ manual: true, missingQuantities: 1 }, '21/12 a 30/12 · 1 item sem quantidade'],
      [{ manual: true, missingQuantities: 2 }, '21/12 a 30/12 · 2 itens sem quantidade'],
      [{ pending: 2 }, '21/12 a 30/12 · R$ 6.265,09 · 2 produtos a ligar'],
      [{ pending: 1 }, '21/12 a 30/12 · R$ 6.265,09 · 1 produto a ligar'],
      [{ sending: true }, 'Não feche esta página.'],
    ]

    for (const [changes, text] of rows) expect(postingBarStatus(state(changes))).toEqual({ text, ready: false })
  })

  it('is ready with everything linked, by file and by hand', () => {
    // Sales 37 · case 03
    expect(postingBarStatus(state())).toEqual({ text: '21/12 a 30/12 · R$ 6.265,09 · tudo ligado', ready: true })
    expect(postingBarStatus(state({ manual: true, lines: 12, revenue: '10.00' })).text).toBe('21/12 a 30/12 · R$ 10,00 · 12 itens')
    expect(postingBarStatus(state({ manual: true, lines: 1, revenue: null })).text).toBe('21/12 a 30/12 · sem faturamento · 1 item')
  })

  it('tells the ignored products apart from the linked ones when nothing is left to link', () => {
    // Sales 37, revision 3: with products in "Ignorar", "tudo ligado" was not true
    expect(postingBarStatus(state({ ignored: 72 }))).toEqual({ text: '21/12 a 30/12 · R$ 6.265,09 · nada a ligar · 72 ignorados', ready: true })
    expect(postingBarStatus(state({ ignored: 1 })).text).toBe('21/12 a 30/12 · R$ 6.265,09 · nada a ligar · 1 ignorado')
    expect(postingBarStatus(state({ ignored: 5, pending: 2 })).text).toBe('21/12 a 30/12 · R$ 6.265,09 · 2 produtos a ligar')
  })

  it('writes one day once and both years when they differ', () => {
    // Sales 37 · case 03
    expect(barPeriod({ start: '2026-12-30', end: '2026-12-30' })).toBe('30/12')
    expect(barPeriod({ start: '2026-12-29', end: '2027-01-04' })).toBe('29/12/2026 a 04/01/2027')
  })

  it('divides the revenue by the quantity, half up to cents', () => {
    // Sales 42 · case 01
    expect(averagePrice('313.89', '6.500')).toBe('48.29')
    expect(averagePrice('10.00', '3.000')).toBe('3.33')
    expect(averagePrice('0.05', '2.000')).toBe('0.03')
    expect(averagePrice('1234567.89', '1.000')).toBe('1234567.89')
  })
})
