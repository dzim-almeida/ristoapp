// Pure helpers of the sales screens: dates, percentages and the texts of a line (Sales 10 §9.2).
import { addDecimal, compareDecimal, formatDecimal, formatMoney } from '@/shared/utils/decimal'

import { manualQuantitySchema } from './schemas/manual.schema'
import type {
  Coverage,
  ImportResult,
  ItemOption,
  ItemSituation,
  ManualKind,
  ManualLine,
  ManualLineInput,
  PairingCounts,
  PairingProduct,
  PeriodPreset,
  PostingListEntry,
  PostingItem,
  PostingPeriod,
  PostingRequest,
  PreviewItem,
  PreviewLot,
  ProductRowInput,
  RecipeOption,
  Shortfall,
  ShortfallShare,
  StockUnit,
} from './types'

export type ProductGroup = 'suggested' | 'no-value' | 'top-sellers'

const DAY_MS = 24 * 60 * 60 * 1000

/** "YYYY-MM-DD" → its three parts, without going through Date (no time zone shift). */
function dayParts(day: string): { year: string; month: string; date: string } {
  const [year = '', month = '', date = ''] = day.split('-')
  return { year, month, date }
}

/** "09/11/2026" */
export function formatDay(day: string): string {
  const { year, month, date } = dayParts(day)
  return `${date}/${month}/${year}`
}

/** "03/11 a 09/11/2026"; with two years, both: "29/12/2025 a 04/01/2026". */
export function formatPeriod(start: string, end: string): string {
  const first = dayParts(start)
  const last = dayParts(end)
  const head = first.year === last.year ? `${first.date}/${first.month}` : formatDay(start)
  return `${head} a ${formatDay(end)}`
}

/** "03/11 a 09/11": the period of a card, without the year. */
export function formatShortPeriod(start: string, end: string): string {
  const first = dayParts(start)
  const last = dayParts(end)
  return `${first.date}/${first.month} a ${last.date}/${last.month}`
}

const pad = (value: number) => String(value).padStart(2, '0')

/** "10/11/2026 · 09:12", in the browser's time. */
export function formatDateTime(iso: string): string {
  const moment = new Date(iso)
  const day = `${pad(moment.getDate())}/${pad(moment.getMonth() + 1)}/${moment.getFullYear()}`
  return `${day} · ${pad(moment.getHours())}:${pad(moment.getMinutes())}`
}

/** "92.0" → "92%": the frame shows whole numbers (D6); null (no revenue) → "—". */
export function formatPercent(value: string | null): string {
  return value === null ? '—' : `${Math.round(Number(value))}%`
}

const plural = (count: number, one: string, many: string) => `${count} ${count === 1 ? one : many}`

/** "Excel · 169 produtos", "CSV · 171 produtos" or "Manual · 12 itens". */
export function originLabel(entry: PostingListEntry): string {
  if (entry.source === 'manual') return `Manual · ${plural(entry.products_count, 'item', 'itens')}`
  const format = entry.file_format === 'xlsx' ? 'Excel' : entry.file_format === 'csv' ? 'CSV' : 'Arquivo'
  return `${format} · ${plural(entry.products_count, 'produto', 'produtos')}`
}

/** "3 com divergência" or "sem divergência". */
export function shortfallLabel(count: number): string {
  return count > 0 ? `${count} com divergência` : 'sem divergência'
}

/** "há 1 dia", "há 9 dias". */
export function daysAgoLabel(days: number): string {
  return `há ${plural(days, 'dia', 'dias')}`
}

/** First instant of a period of the filter, in UTC (Sales 10 §8); null = the whole history. */
export function periodStart(preset: PeriodPreset | null, now: Date): string | null {
  if (preset === null) return null
  if (preset === 'mes') return new Date(Date.UTC(now.getUTCFullYear(), now.getUTCMonth(), 1)).toISOString()
  const today = Date.UTC(now.getUTCFullYear(), now.getUTCMonth(), now.getUTCDate())
  const days = preset === '30-dias' ? 30 : 90
  return new Date(today - days * DAY_MS).toISOString()
}

// --- upload and period (Sales 11) ----------------------------------------------------------------

/** "YYYY-MM-DD" → days since the epoch, in UTC (no time zone shift between days). */
function dayNumber(day: string): number {
  const { year, month, date } = dayParts(day)
  return Date.UTC(Number(year), Number(month) - 1, Number(date)) / DAY_MS
}

function dayFromNumber(value: number): string {
  return new Date(value * DAY_MS).toISOString().slice(0, 10)
}

/** The day in the browser's time, "YYYY-MM-DD" (decision 22: the dates of the period are local). */
export function localDay(now: Date): string {
  return `${now.getFullYear()}-${pad(now.getMonth() + 1)}-${pad(now.getDate())}`
}

export function addDays(day: string, days: number): string {
  return dayFromNumber(dayNumber(day) + days)
}

/** From the day after the last posting until yesterday (Sales 11 §9.1); nothing without a posting. */
export function suggestPeriod(postedUntil: string | null, today: string): PostingPeriod | null {
  if (postedUntil === null) return null
  const yesterday = addDays(today, -1)
  const next = addDays(postedUntil, 1)
  return { start: next < yesterday ? next : yesterday, end: yesterday }
}

/** Both days counted: "10 dias", "1 dia". */
export function periodDays(start: string, end: string): string {
  return plural(dayNumber(end) - dayNumber(start) + 1, 'dia', 'dias')
}

const dayMonth = (day: string) => {
  const { month, date } = dayParts(day)
  return `${date}/${month}`
}

/** The days a period shares with a posting: "10/11", "08/11 e 09/11" or "de 08/11 a 17/11". */
export function overlapDays(period: PostingPeriod, overlap: { period_start: string; period_end: string }): string {
  const start = period.start > overlap.period_start ? period.start : overlap.period_start
  const end = period.end < overlap.period_end ? period.end : overlap.period_end
  const days = dayNumber(end) - dayNumber(start) + 1
  if (days <= 1) return dayMonth(start)
  if (days === 2) return `${dayMonth(start)} e ${dayMonth(end)}`
  return `de ${dayMonth(start)} a ${dayMonth(end)}`
}

const ONE_DECIMAL = new Intl.NumberFormat('pt-BR', { maximumFractionDigits: 1 })

/** "14 KB", "1,2 MB" */
export function formatFileSize(bytes: number): string {
  if (bytes < 1024 * 1024) return `${Math.max(1, Math.round(bytes / 1024))} KB`
  return `${ONE_DECIMAL.format(bytes / (1024 * 1024))} MB`
}

/** The checks of the screen before sending (Sales 11 §6); the server stays the authority. */
export function uploadFileError(file: File, maxBytes: number, extensions: string[]): string | null {
  const name = file.name.toLowerCase()
  if (!extensions.some((extension) => name.endsWith(extension))) {
    return 'Use um arquivo CSV ou Excel (.xlsx) do relatório de vendas do caixa.'
  }
  if (file.size > maxBytes) return 'O arquivo passa de 5 MB. Gere o relatório de um período menor.'
  return null
}

// --- pairing (Sales 12) ------------------------------------------------------------------------------

const sumOf = (values: string[], places: number) => values.reduce((total, value) => addDecimal(total, value, places), '0')

/** Half up to one place, as the backend (Sales 03 §6.1); null when there is nothing to cover. */
function shareOf(covered: string, total: string): Coverage['revenue'] {
  const percent = Number(total) > 0 ? (Math.round((Number(covered) / Number(total)) * 1000 + Number.EPSILON) / 10).toFixed(1) : null
  return { covered, total, percent }
}

/**
 * The coverage the backend computes, again on the screen after each link (D1): only a recipe or a
 * resale item covers; the revenue is over the rows that have it.
 */
export function computeCoverage(products: PairingProduct[]): Coverage {
  const withRevenue = products.filter((product) => product.revenue !== null)
  const linked = (product: PairingProduct) => product.status === 'linked'
  return {
    revenue: shareOf(
      sumOf(withRevenue.filter(linked).map((product) => product.revenue!), 2),
      sumOf(withRevenue.map((product) => product.revenue!), 2),
    ),
    units: shareOf(sumOf(products.filter(linked).map((product) => product.quantity), 3), sumOf(products.map((product) => product.quantity), 3)),
  }
}

export function computeCounts(products: PairingProduct[]): PairingCounts {
  const count = (status: PairingProduct['status']) => products.filter((product) => product.status === status).length
  return { total: products.length, linked: count('linked'), ignored: count('ignored'), suggested: count('suggested'), pending: count('pending') }
}

/** "R$ 740,00" and "8%": the revenue left in "Ignorar" and its share of the whole revenue. */
export function ignoredShare(products: PairingProduct[]): { value: string; percent: string } {
  const revenues = (list: PairingProduct[]) => sumOf(list.flatMap((product) => (product.revenue === null ? [] : [product.revenue])), 2)
  const ignored = revenues(products.filter((product) => product.status === 'ignored'))
  const total = revenues(products)
  const percent = Number(total) > 0 ? Math.round((Number(ignored) / Number(total)) * 100) : 0
  return { value: formatMoney(ignored), percent: `${percent}%` }
}

/** Rank inside "Com sugestão": recipes of high confidence, then to review, then the ignores (Sales 17 D3). */
function suggestionRank(product: PairingProduct): number {
  const suggestion = product.suggestion
  if (!suggestion || suggestion.kind === 'ignore') return 2
  return suggestion.confidence === 'high' ? 0 : 1
}

/** The group of a row: with `suggestedFirst` (the pending tab), a suggested row goes to "Com sugestão". */
export function productGroup(product: PairingProduct, suggestedFirst = false): ProductGroup {
  if (suggestedFirst && product.status === 'suggested') return 'suggested'
  return product.no_value ? 'no-value' : 'top-sellers'
}

/**
 * The rows with the group each one opens: the suggested ones first when asked (Sales 17), then no
 * value, then the best sellers. Inside a group the order of the backend is kept (a stable sort).
 */
export function groupProducts(
  products: PairingProduct[],
  { suggestedFirst = false }: { suggestedFirst?: boolean } = {},
): { product: PairingProduct; group: ProductGroup | null }[] {
  const order: ProductGroup[] = ['suggested', 'no-value', 'top-sellers']
  const sorted = products
    .map((product) => ({ product, group: productGroup(product, suggestedFirst) }))
    .sort((a, b) => {
      const byGroup = order.indexOf(a.group) - order.indexOf(b.group)
      return byGroup || (a.group === 'suggested' ? suggestionRank(a.product) - suggestionRank(b.product) : 0)
    })
  return sorted.map((item, index) => ({ product: item.product, group: sorted[index - 1]?.group === item.group ? null : item.group }))
}

const plain = (text: string) =>
  text
    .normalize('NFD')
    .replace(/[\u0300-\u036f]/g, '')
    .toLowerCase()
    .trim()

/** By name or code, without accents or case; a blank term finds everything. */
export function matchesSearch(product: PairingProduct, term: string): boolean {
  const wanted = plain(term)
  return !wanted || plain(product.name).includes(wanted) || plain(product.code).includes(wanted)
}

// --- manual entry (Sales 13) -----------------------------------------------------------------------

/** "REC-051 · Frutos do mar", "Insumo · Bebidas" or "Insumo · Bebidas · não marcado como revenda". */
export function optionSubtitle(option: RecipeOption | ItemOption): string {
  if ('code' in option) return `${option.code} · ${option.category}`
  return option.is_resale ? `Insumo · ${option.category}` : `Insumo · ${option.category} · não marcado como revenda`
}

export function typeLabel(kind: ManualKind): string {
  return kind === 'recipe' ? 'PRATO' : 'REVENDA'
}

export function manualKey(kind: ManualKind, id: string): string {
  return `${kind}:${id}`
}

export function isAdded(lines: ManualLine[], kind: ManualKind, id: string): boolean {
  const key = manualKey(kind, id)
  return lines.some((line) => line.key === key)
}

/** Lines with a valid quantity. */
export function countFilled(lines: ManualLine[]): number {
  return lines.filter((line) => manualQuantitySchema.safeParse(line.quantity).success).length
}

/** Lines without any quantity typed. */
export function missingQuantity(lines: ManualLine[]): number {
  return lines.filter((line) => !line.quantity?.trim()).length
}

/** "5 itens com quantidade", "1 item com quantidade". */
export function filledLabel(count: number): string {
  return `${count} ${count === 1 ? 'item' : 'itens'} com quantidade`
}

/** The lines of the manual PostingRequest (§8); the quantity goes as the field's decimal text. */
export function toManualLines(lines: ManualLine[]): ManualLineInput[] {
  return lines.map((line) => {
    const quantity = (line.quantity ?? '').trim().replace(',', '.')
    return line.kind === 'recipe'
      ? { target_kind: 'recipe', recipe_id: line.id, quantity }
      : { target_kind: 'resale_item', item_id: line.id, quantity }
  })
}

// --- review and result (Sales 14) --------------------------------------------------------------------

/** The rows of the upload as the API takes them (pairing and posting). */
export function productRows(imported: ImportResult | null): ProductRowInput[] {
  return (imported?.rows ?? []).map((row) => ({
    code: row.code,
    name: row.name,
    quantity: row.quantity,
    unit_price: row.unit_price,
    revenue: row.revenue,
  }))
}

/** The PostingRequest of the draft (§8), or null when it is not complete. */
export function buildPostingRequest(state: {
  source: 'file' | 'manual' | null
  period: PostingPeriod | null
  imported: ImportResult | null
  manualLines: ManualLine[]
}): PostingRequest | null {
  if (!state.period) return null
  const period = { period_start: state.period.start, period_end: state.period.end }
  if (state.source === 'manual') return state.manualLines.length ? { source: 'manual', ...period, lines: toManualLines(state.manualLines) } : null
  if (state.source !== 'file' || !state.imported) return null
  const { name, size, sha256, uploaded_at } = state.imported.file
  return { source: 'file', ...period, file: { name, size, sha256, uploaded_at }, rows: productRows(state.imported) }
}

const UNIT_LABELS: Record<StockUnit, string> = { kg: 'kg', g: 'g', l: 'L', ml: 'ml', un: 'un' }

/** "−8,7 kg", "6,4 kg", "0 L": comma, a real minus sign, no trailing zeros. */
export function formatQuantity(value: string, unit: StockUnit): string {
  const text = formatDecimal(value, { maxPlaces: 3 })
  return `${text.replace('-', '−')} ${UNIT_LABELS[unit]}`
}

/** A quantity going out: "−8,7 kg" ("0 L" when nothing goes). */
export function formatOutflow(value: string, unit: StockUnit): string {
  return compareDecimal(value, '0') === 0 ? formatQuantity(value, unit) : formatQuantity(`-${value}`, unit)
}

/** The balance before the write-off: what is left plus what goes (§3 (e)). */
export function balanceBefore(item: Pick<PreviewItem, 'balance_after' | 'posted'>): string {
  return addDecimal(item.balance_after, item.posted, 3)
}

const hasShortfall = (item: { shortfall: string }) => compareDecimal(item.shortfall, '0') > 0

export function itemSituation(item: PreviewItem | PostingItem): ItemSituation {
  if (hasShortfall(item)) return item.reason === 'ONLY_EXPIRED' ? 'only_expired' : 'shortfall'
  const below = 'below_minimum_after' in item ? item.below_minimum_after : item.below_minimum
  return below ? 'below_minimum' : 'posted'
}

/** Items with a shortfall or below the minimum. */
export function problemCount(items: PreviewItem[]): number {
  return items.filter((item) => itemSituation(item) !== 'posted').length
}

/** "Baixos": problems without a shortfall. */
export function lowCount(items: PreviewItem[]): number {
  return items.filter((item) => itemSituation(item) === 'below_minimum').length
}

/** "faltam 2,3 kg" (review), "faltaram 2,3 kg" (result) or "só havia lote vencido". */
export function shortfallText(item: Pick<PreviewItem, 'shortfall' | 'reason' | 'unit'>, when: 'review' | 'result' = 'review'): string {
  if (when === 'review' && item.reason === 'ONLY_EXPIRED') return 'só havia lote vencido'
  return `${when === 'review' ? 'faltam' : 'faltaram'} ${formatQuantity(item.shortfall, item.unit)}`
}

/** The result: what is still open after the resolutions ("faltam 0,8 kg ainda", "resolvida"). */
export function postingShortfallText(item: PostingItem): string {
  if (compareDecimal(item.resolved, '0') === 0) return shortfallText(item, 'result')
  const pending = addDecimal(item.shortfall, `-${item.resolved}`, 3)
  return compareDecimal(pending, '0') > 0 ? `faltam ${formatQuantity(pending, item.unit)} ainda` : 'resolvida'
}

/** "lote OP-2026-084 (vence 20/11)", "lote OP-2026-071 vencido" or "Sem lote"; several joined. */
export function lotLabel(lots: PreviewLot[], now: Date = new Date()): string {
  if (lots.length === 0) return 'Sem lote'
  return lots
    .map((lot) => {
      if (!lot.code) return 'Sem lote'
      if (!lot.expires_at) return `lote ${lot.code}`
      const expires = new Date(lot.expires_at)
      if (expires.getTime() <= now.getTime()) return `lote ${lot.code} vencido`
      return `lote ${lot.code} (vence ${pad(expires.getDate())}/${pad(expires.getMonth() + 1)})`
    })
    .join(', ')
}

/** "Pizza A", "Pizza A e Pizza B", "A, B e C". */
export function joinNames(names: string[]): string {
  if (names.length <= 1) return names.join('')
  return `${names.slice(0, -1).join(', ')} e ${names.at(-1)}`
}

/** "10/11/2026 às 09:12", in the browser's time. */
export function formatDateAt(iso: string): string {
  const moment = new Date(iso)
  return `${pad(moment.getDate())}/${pad(moment.getMonth() + 1)}/${moment.getFullYear()} às ${pad(moment.getHours())}:${pad(moment.getMinutes())}`
}

/** "8 insumos", "1 insumo". */
export function itemsLabel(count: number): string {
  return plural(count, 'insumo', 'insumos')
}

// --- shortfalls (Sales 15) ---------------------------------------------------------------------------

const minDecimal = (a: string, b: string) => (compareDecimal(a, b) <= 0 ? a : b)
const ZERO = '0.000'

/**
 * What a resolution would write off from each posting, oldest first (§9.1, D1): each takes
 * min(pending, left) and the share stops at the first posting not fully covered, as the backend.
 */
export function distribute(shortfall: Pick<Shortfall, 'coverable' | 'postings'>): ShortfallShare[] {
  let left = shortfall.coverable
  let stopped = false
  return shortfall.postings.map((posting) => {
    const writeOff = stopped ? ZERO : addDecimal(minDecimal(posting.pending, left), '0', 3)
    left = addDecimal(left, `-${writeOff}`, 3)
    const remains = addDecimal(posting.pending, `-${writeOff}`, 3)
    if (compareDecimal(remains, '0') > 0) stopped = true
    return { posting, writeOff, remains }
  })
}

/** The balance after the resolution. */
export function afterBalance(shortfall: Pick<Shortfall, 'balance' | 'coverable'>): string {
  return addDecimal(shortfall.balance, `-${shortfall.coverable}`, 3)
}

/** Only a part is covered: "Cobre 1,5 kg dos 2,3 kg"; null when it covers all or nothing. */
export function coverageNote(shortfall: Pick<Shortfall, 'coverable' | 'pending' | 'unit'>): string | null {
  if (compareDecimal(shortfall.coverable, '0') <= 0 || compareDecimal(shortfall.coverable, shortfall.pending) >= 0) return null
  return `Cobre ${formatQuantity(shortfall.coverable, shortfall.unit)} dos ${formatQuantity(shortfall.pending, shortfall.unit)}`
}

export function reasonLabel(reason: Shortfall['reason']): string {
  return { NO_STOCK: 'SEM SALDO', ONLY_EXPIRED: 'SÓ LOTE VENCIDO', MIXED: 'VÁRIOS MOTIVOS' }[reason]
}
