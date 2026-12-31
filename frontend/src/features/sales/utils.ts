// Pure helpers of the sales screens: dates, percentages and the texts of a line (Sales 10 §9.2).
import { addDecimal, compareDecimal, formatDecimal, formatMoney } from '@/shared/utils/decimal'

import { PERIOD_MAX_DAYS } from './constants'
import type {
  ConsumptionRow,
  Coverage,
  ImportResult,
  ItemKindFilter,
  ItemOption,
  ManualKind,
  ManualLine,
  ManualLineInput,
  PairingCounts,
  PairingProduct,
  PeriodPreset,
  PostingItem,
  PostingListEntry,
  PostingPeriod,
  PostingProduct,
  PostingRequest,
  PreviewItem,
  ProductRowInput,
  RecipeOption,
  SalesRange,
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

/** "03/11 a 09/11/2026"; with two years, both: "29/12/2025 a 04/01/2026"; one day: "30/12/2026". */
export function formatPeriod(start: string, end: string): string {
  if (start === end) return formatDay(start)
  const first = dayParts(start)
  const last = dayParts(end)
  const head = first.year === last.year ? `${first.date}/${first.month}` : formatDay(start)
  return `${head} a ${formatDay(end)}`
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

/** "há 1 dia", "há 9 dias". */
export function daysAgoLabel(days: number): string {
  return `há ${plural(days, 'dia', 'dias')}`
}

/** The sales days of a period of the filter; `today` is the operational one (Sales 41 §7). */
export function salesRange(preset: PeriodPreset | null, today: string): SalesRange {
  if (preset === null) return { from: null, to: null }
  if (preset === '30-dias') return { from: addDays(today, -29), to: today }
  if (preset === '90-dias') return { from: addDays(today, -89), to: today }
  const firstOfMonth = `${today.slice(0, 7)}-01`
  if (preset === 'mes') return { from: firstOfMonth, to: today }
  const lastOfPrevious = addDays(firstOfMonth, -1)
  return { from: `${lastOfPrevious.slice(0, 7)}-01`, to: lastOfPrevious }
}

const MONTHS = [
  'janeiro', 'fevereiro', 'março', 'abril', 'maio', 'junho',
  'julho', 'agosto', 'setembro', 'outubro', 'novembro', 'dezembro',
]

/** The title of the cards: which sales they speak of (decision 262). */
export function rangeTitle(preset: PeriodPreset | null, range: SalesRange): string {
  if (!range.from || !range.to) return 'Todas as vendas lançadas'
  if (preset === 'mes' || preset === 'mes-passado') {
    const { year, month } = dayParts(range.from)
    return `Vendas de ${MONTHS[Number(month) - 1]}/${year}`
  }
  return `Vendas de ${formatPeriod(range.from, range.to)}`
}

/** "03/12 a 05/12", or "Ter 08/12" for one day: a range of missing days. */
export function missingRangeLabel({ start, end }: { start: string; end: string }): string {
  return start === end ? `${formatWeekday(start)} ${dayMonth(start)}` : `${dayMonth(start)} a ${dayMonth(end)}`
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

const OPERATIONAL_DAY_START_HOUR = 4
const SAO_PAULO_DAY = new Intl.DateTimeFormat('en-CA', { timeZone: 'America/Sao_Paulo', year: 'numeric', month: '2-digit', day: '2-digit' })

/** Today as the count and the API read it: the day from 4 a.m. to 4 a.m. in São Paulo (count decision 131). */
export function operationalToday(now: Date): string {
  return SAO_PAULO_DAY.format(new Date(now.getTime() - OPERATIONAL_DAY_START_HOUR * 60 * 60 * 1000))
}

const WEEKDAYS = ['Dom', 'Seg', 'Ter', 'Qua', 'Qui', 'Sex', 'Sáb']

/** "Ter" of "2026-11-10". */
export function formatWeekday(day: string): string {
  return WEEKDAYS[new Date(dayNumber(day) * DAY_MS).getUTCDay()]!
}

/** A day of the calendar as text: "2026-02-30" has the shape and is not one. For values of the URL:
 *  the date picker throws on an impossible day. */
export function isCalendarDay(value: unknown): value is string {
  return typeof value === 'string' && /^\d{4}-\d{2}-\d{2}$/.test(value) && dayFromNumber(dayNumber(value)) === value
}

export function addDays(day: string, days: number): string {
  return dayFromNumber(dayNumber(day) + days)
}

/** From the first day still open after the last posting to yesterday, without the marked days at both
 *  ends; at most 92 days (Sales 37 §7.3; decision 251). null when everything is posted, or without any
 *  posting. */
export function suggestPeriod(postedUntil: string | null, marked: ReadonlySet<string>, today: string): PostingPeriod | null {
  if (postedUntil === null) return null
  let start = addDays(postedUntil, 1)
  let end = addDays(today, -1)
  while (start <= end && marked.has(start)) start = addDays(start, 1)
  while (end >= start && marked.has(end)) end = addDays(end, -1)
  if (start > end) return null
  const longest = addDays(start, PERIOD_MAX_DAYS - 1)
  return { start, end: end > longest ? longest : end }
}

/** The period of the action bar: "21/12 a 30/12", "30/12", or both years when they differ. */
export function barPeriod(period: PostingPeriod): string {
  const { start, end } = period
  if (start === end) return dayMonth(start)
  if (dayParts(start).year !== dayParts(end).year) return `${formatDay(start)} a ${formatDay(end)}`
  return `${dayMonth(start)} a ${dayMonth(end)}`
}

/** Both days counted: "10 dias", "1 dia". */
export function periodDays(start: string, end: string): string {
  return plural(dayNumber(end) - dayNumber(start) + 1, 'dia', 'dias')
}

/** "10/11" */
export const dayMonth = (day: string) => {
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
    // Only when true: an API before Sales 31 refuses an unknown field
    ...(row.unread_value === null ? {} : { value_unread: true as const }),
  }))
}

/** The PostingRequest of the draft (§8), or null when it is not complete. */
export function buildPostingRequest(state: {
  source: 'file' | 'manual' | null
  period: PostingPeriod | null
  imported: ImportResult | null
  manualLines: ManualLine[]
  manualRevenue?: string | null
}): PostingRequest | null {
  if (!state.period) return null
  const period = { period_start: state.period.start, period_end: state.period.end }
  if (state.source === 'manual') {
    if (!state.manualLines.length) return null
    // Never null: without a total, the body is the one of before (Sales 29 §7)
    const revenue = (state.manualRevenue ?? '').trim()
    return { source: 'manual', ...period, lines: toManualLines(state.manualLines), ...(revenue ? { revenue } : {}) }
  }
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

/** The kind of an item for the type filter: a raw item marked as resale counts as resale (§9). */
export function itemKindOf(item: Pick<PreviewItem, 'kind'>, isResale: boolean): ItemKindFilter {
  if (item.kind === 'semi_prepared') return 'semi_prepared'
  return isResale ? 'resale' : 'raw'
}

/** "Proteínas · comprado", "Bebidas · revenda" or "Produzido" (K02, K03). */
export function itemSubtitle(item: Pick<PreviewItem, 'kind' | 'category'>, isResale: boolean): string {
  const kind = itemKindOf(item, isResale)
  if (kind === 'semi_prepared') return 'Produzido'
  return `${item.category} · ${kind === 'resale' ? 'revenda' : 'comprado'}`
}

/** By name (no accents, no case) and by kind, in the client (D5). */
export function filterExpectedItems<T extends Pick<PreviewItem, 'name' | 'kind'>>(
  items: T[],
  filters: { search: string; kind: ItemKindFilter | null },
  isResale: (item: T) => boolean,
): T[] {
  const term = normalize(filters.search.trim())
  return items.filter(
    (item) =>
      (!term || normalize(item.name).includes(term)) && (filters.kind === null || itemKindOf(item, isResale(item)) === filters.kind),
  )
}

const normalize = (text: string) => text.normalize('NFD').replace(/\p{Diacritic}/gu, '').toLowerCase()

/** "R$ 25,00 / kg"; "—" without a cost. */
export function formatUnitCost(cost: string | null, unit: StockUnit): string {
  return cost === null ? '—' : `${formatMoney(cost)} / ${UNIT_LABELS[unit]}`
}

// --- expected consumption (Sales 36 §7) ---------------------------------------------------------------

/** The lines of the review or of the stored posting in one shape. The review has no resale flag: the
 *  draft says what went to a resale item (`resaleIds`). */
export function toConsumptionRows(items: (PreviewItem | PostingItem)[], resaleIds: ReadonlySet<string> = new Set()): ConsumptionRow[] {
  return items.map((item) => ({
    id: item.item_id,
    name: item.name,
    category: item.category,
    kind: item.kind,
    isResale: 'is_resale' in item ? item.is_resale : resaleIds.has(item.item_id),
    unit: item.unit,
    quantity: item.requested,
    value: item.total_value,
    ...('unit_cost' in item ? { unitCost: item.unit_cost } : {}),
  }))
}

/** The most expensive first, then by name (decision 244). */
export function sortByValue(rows: ConsumptionRow[]): ConsumptionRow[] {
  return [...rows].sort((a, b) => compareDecimal(b.value, a.value) || a.name.localeCompare(b.name, 'pt-BR'))
}

/** Without a cost: said by the review, or a stored value of zero, the only sign the posting keeps (254). */
export function hasNoCost(row: ConsumptionRow): boolean {
  return row.unitCost === null || (row.unitCost === undefined && compareDecimal(row.value, '0') === 0)
}

/** "18,4% do total", over the sum of the list; "—" when it sums to zero (Sales 36 D4). */
export function shareOfTotal(value: string, total: string): string {
  const percent = shareOf(value, total).percent
  return percent === null ? '—' : `${percent.replace('.', ',')}% do total`
}

export const sumValues = (rows: ConsumptionRow[]) => sumOf(rows.map((row) => row.value), 2)

/** The revenue of the products that have one. */
export const sumRevenues = (products: { revenue: string | null }[]) =>
  sumOf(products.flatMap((product) => (product.revenue === null ? [] : [product.revenue])), 2)

// --- sold products of a posting (Sales 42 §7.2) ------------------------------------------------------

/** "313.89" as whole cents, "6.500" as whole thousandths: exact, without float. */
function scaled(value: string, places: number): bigint {
  const [integer, fraction = ''] = value.split('.')
  return BigInt(integer + fraction.padEnd(places, '0').slice(0, places))
}

/** What one unit brought in, discounts included: revenue ÷ quantity, half up to cents (D2). The API
 *  sends a quantity above zero, with up to 3 places. */
export function averagePrice(revenue: string, quantity: string): string {
  const thousandths = scaled(quantity, 3)
  const two = BigInt(2)
  const cents = (scaled(revenue, 2) * BigInt(1000) * two + thousandths) / (thousandths * two)
  const text = cents.toString().padStart(3, '0')
  return `${text.slice(0, -2)}.${text.slice(-2)}`
}

/** The best sellers first; without value, at the end by quantity. */
export function sortSold<T extends Pick<PostingProduct, 'revenue' | 'quantity' | 'name'>>(products: T[]): T[] {
  return [...products].sort((a, b) => {
    if (a.revenue !== null && b.revenue !== null) return compareDecimal(b.revenue, a.revenue) || a.name.localeCompare(b.name, 'pt-BR')
    if (a.revenue !== b.revenue) return a.revenue === null ? 1 : -1
    return compareDecimal(b.quantity, a.quantity) || a.name.localeCompare(b.name, 'pt-BR')
  })
}

/** "Ficha · Pizza de Calabresa G · REC-014", "Revenda · Chopp 350 ml" or "Ignorado": the names of the
 *  day of the posting. A resale item that rounded to zero is not among the lines: no name (§6). */
export function soldDestination(product: PostingProduct, itemNames: ReadonlyMap<string, string>): string {
  if (product.target_kind === 'ignore') return 'Ignorado'
  if (product.target_kind === 'resale_item') {
    const name = product.item_id ? itemNames.get(product.item_id) : undefined
    return name ? `Revenda · ${name}` : 'Item de revenda'
  }
  return `Ficha · ${product.recipe_name} · ${product.recipe_code}`
}

/** By name or code, without accents or case. */
export function matchesSold(product: Pick<PostingProduct, 'name' | 'code'>, term: string): boolean {
  const wanted = plain(term)
  return !wanted || plain(product.name).includes(wanted) || plain(product.code ?? '').includes(wanted)
}

/** "5% do total", one place only when it says something: "4,9% do total". */
export function shortShare(value: string, total: string): string {
  return shareOfTotal(value, total).replace(',0%', '%')
}

// --- batches of the pairing --------------------------------------------------------------------------

/** How many rows have a suggestion to link (a dish or a resale item): ignoring them drops it. */
export function countLinkSuggestions(products: PairingProduct[]): number {
  return products.filter((product) => product.suggestion && product.suggestion.kind !== 'ignore').length
}

/** The items the review sells as resale: what the pairing or the manual entry sent to an item. */
export function resaleItemIds(draft: { pairing: PairingProduct[] | null; manualLines: ManualLine[] }): Set<string> {
  const ids = new Set<string>()
  for (const product of draft.pairing ?? []) {
    if (product.link?.target_kind === 'resale_item' && product.link.item) ids.add(product.link.item.id)
  }
  for (const line of draft.manualLines) if (line.kind === 'resale_item') ids.add(line.id)
  return ids
}

/** Puts the focus somewhere once nobody has it: a dialog gives it back only after its closing animation. */
export function focusWhenFree(find: () => HTMLElement | null | undefined, tries = 10): void {
  setTimeout(() => {
    const free = !document.activeElement || document.activeElement === document.body
    if (free) find()?.focus()
    else if (tries > 0) focusWhenFree(find, tries - 1)
  }, 50)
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

// --- the one-page posting (Sales 37) ------------------------------------------------------------------

export interface PostingBarState {
  manual: boolean
  /** A file read, or a manual line added. */
  hasContent: boolean
  /** The file was refused: the admin says which columns are which. */
  choosingColumns?: boolean
  /** The value column still to be explained, or null. */
  question: string | null
  /** Valid on the screen and not refused by the server; null when missing or broken. */
  period: PostingPeriod | null
  allIgnored: boolean
  /** Manual lines without a usable quantity. */
  missingQuantities: number
  /** File products still without a link. */
  pending: number
  /** File products in "Ignorar": they are settled, but not linked. */
  ignored?: number
  /** The revenue of the report or typed; null when there is none. */
  revenue: string | null
  lines: number
  sending: boolean
}

/** What the bar says and whether "Lançar vendas" can be pressed: the first row that fits (§8.7). */
export function postingBarStatus(state: PostingBarState): { text: string; ready: boolean } {
  const blocked = (text: string) => ({ text, ready: false })
  if (state.sending) return blocked('Não feche esta página.')
  if (state.choosingColumns) return blocked('Diga quais são as colunas do relatório.')
  if (!state.hasContent) return blocked(state.manual ? 'Adicione os itens vendidos.' : 'Envie o relatório para começar.')
  if (state.question) return blocked(`Responda o que a coluna “${state.question}” traz.`)
  if (!state.period) return blocked('Informe o período das vendas.')
  if (state.allIgnored) return blocked('Todos os produtos estão em Ignorar: não há o que lançar.')
  const period = barPeriod(state.period)
  if (state.manual && state.missingQuantities > 0) {
    return blocked(`${period} · ${plural(state.missingQuantities, 'item', 'itens')} sem quantidade`)
  }
  const revenue = state.revenue === null ? 'sem faturamento' : formatMoney(state.revenue)
  if (state.pending > 0) return blocked(`${period} · ${revenue} · ${plural(state.pending, 'produto a ligar', 'produtos a ligar')}`)
  const settled = state.ignored ? `nada a ligar · ${plural(state.ignored, 'ignorado', 'ignorados')}` : 'tudo ligado'
  const rest = state.manual ? plural(state.lines, 'item', 'itens') : settled
  return { text: `${period} · ${revenue} · ${rest}`, ready: true }
}
