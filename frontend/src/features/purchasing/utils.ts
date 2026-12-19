import type { ApiError } from '@/shared/api/errors'
import { addDecimal, compareDecimal, formatDecimal, formatMoney, multiplyDecimal } from '@/shared/utils/decimal'
import { formatPhone, normalizePhone } from '@/shared/utils/phone'

import {
  ANALYSIS_NAMES_MAX,
  BIWEEKLY_DAYS,
  CALENDAR_LOOKAHEAD_DAYS,
  CANCEL_PURCHASE_BLOCKED_HINT,
  FREQUENCY_LABELS,
  FROM_LIST_CODE,
  LIST_TIMEZONE,
  LIST_PROBLEM_LABELS,
  PRICE_SOURCE_LABELS,
  PURCHASE_LIST_ITEMS_REVIEW_NOTICE,
  PURCHASE_STATUS_BADGES,
  SUPPLIER_SOURCE_LABELS,
  UNIT_LABELS,
  UNIT_RATIO_TO_BASE,
  WEEKDAY_SHORT,
} from './constants'

import type {
  CorrectReceiptBody,
  CreatePurchaseBody,
  CreateSupplierPayload,
  PriceAnalysis,
  PriceAnalysisLine,
  PriceAnalysisOrder,
  PriceAnalysisTotals,
  CreatePurchaseListBody,
  ActionFeedback,
  Delivery,
  DeliveryFeedback,
  DeliveryLineValues,
  DraftLine,
  ItemsBlockIndex,
  ItemSupplier,
  LineStock,
  PackageRef,
  Recommendation,
  PurchaseDraftValues,
  PurchaseFilters,
  PurchaseItem,
  PurchaseItemOption,
  PurchaseItemRequest,
  PurchaseListEntry,
  PurchaseRowAction,
  PurchaseListDetail,
  PurchaseListFeedback,
  PurchaseListFormValues,
  PurchaseListFrequency,
  PurchaseListItem,
  PurchaseListLastPurchase,
  PurchaseListRow,
  Purchase,
  Receipt,
  ReceiveDeliveryBody,
  SupplierOrder,
  UpdatePurchaseBody,
  UpdatePurchaseListBody,
  PendingItemChanges,
  Supplier,
  SupplierOption,
  SupplierItem,
  SupplierItemRef,
  SupplierEditValues,
  SupplierFormValues,
  SupplierItemsBlock,
  UpdateSupplierPayload,
  VendorFormRow,
  VendorPayload,
} from './types'

const DATE = new Intl.DateTimeFormat('pt-BR', { day: '2-digit', month: '2-digit', year: 'numeric' })

const DATE_TIME = new Intl.DateTimeFormat('pt-BR', {
  day: '2-digit', month: '2-digit', year: 'numeric', hour: '2-digit', minute: '2-digit',
}) // fmt: skip

/** "compra" or "compras" in the range of the table footer. */
export function purchasesNoun(count: number): string {
  return count === 1 ? 'compra' : 'compras'
}

/** "rascunho" or "rascunhos" in the range of the table footer. */
export function draftsNoun(count: number): string {
  return count === 1 ? 'rascunho' : 'rascunhos'
}

/** "16/12/2026 às 17:40", in the browser time zone. */
export function formatDateTime(iso: string): string {
  const [date, time] = DATE_TIME.format(new Date(iso)).split(', ')
  return `${date} às ${time}`
}

/** The key of the status badge: a placed purchase with something received is "receiving" (decision 12). */
export function purchaseStatusKey(entry: { status: PurchaseListEntry['status']; receiving: boolean }) {
  return entry.status === 'placed' && entry.receiving ? ('receiving' as const) : entry.status
}

/** "Feita em 16/12/2026", "Concluída em …" or "Cancelada em …": the date of the fact of each status. */
export function purchaseDateText(entry: PurchaseListEntry): string {
  if (entry.status === 'completed' && entry.completed_at) return `Concluída em ${formatDate(entry.completed_at)}`
  if (entry.status === 'cancelled' && entry.cancelled_at) return `Cancelada em ${formatDate(entry.cancelled_at)}`
  if (entry.placed_at) return `Feita em ${formatDate(entry.placed_at)}`
  return `Criada em ${formatDate(entry.created_at)}`
}

/** "CP-0047 · da lista Hortifrúti da semana", or only the code when the purchase did not come from a list (Purchasing 18). */
export function sourceListText(entry: Pick<PurchaseListEntry, 'code' | 'source_list'>): string {
  return entry.source_list ? FROM_LIST_CODE(entry.code, entry.source_list.name) : entry.code
}

/** The items of the menu ⋯ of a row, by situation (Purchasing 18 §9.4); "Cancelar compra" is blocked by a receipt (D7). */
export function rowActions(entry: Pick<PurchaseListEntry, 'status' | 'receiving'>): { action: PurchaseRowAction; disabled: boolean; hint: string | null }[] {
  const item = (action: PurchaseRowAction, disabled = false, hint: string | null = null) => ({ action, disabled, hint })
  switch (entry.status) {
    case 'draft':
      return [item('open'), item('discard')]
    case 'placed':
      return [item('open'), item('receive'), item('cancel', entry.receiving, entry.receiving ? CANCEL_PURCHASE_BLOCKED_HINT : null)]
    case 'completed':
      return [item('open'), item('analysis')]
    default:
      return [item('open')]
  }
}

/** "Ceasa Central" or "Ceasa Central (inativo)": the inactive suppliers stay in the filter (D5). */
export function supplierOptionText(option: Pick<SupplierOption, 'name' | 'is_active'>): string {
  return option.is_active ? option.name : `${option.name} (inativo)`
}

/** "A, B, C +2" (the API sends up to 3 names), or "Sem fornecedor" without any. */
export function supplierNamesText(names: string[], count: number): string {
  if (count === 0 || names.length === 0) return 'Sem fornecedor'
  const extra = count - names.length
  return extra > 0 ? `${names.join(', ')} +${extra}` : names.join(', ')
}

/** "fornecedor" or "fornecedores" in the range of the table footer. */
export function suppliersNoun(count: number): string {
  return count === 1 ? 'fornecedor' : 'fornecedores'
}

/** "Sem vendedores", "1 vendedor" or "N vendedores". */
export function vendorCountText(count: number): string {
  if (count === 0) return 'Sem vendedores'
  return count === 1 ? '1 vendedor' : `${count} vendedores`
}

/** "15/12/2026", in the browser time zone. Copied from the inventory: a feature does not import another. */
export function formatDate(iso: string): string {
  return DATE.format(new Date(iso))
}

/** A new empty vendor line; the first one of a supplier is the primary (Purchasing 02 D3). */
export function newVendorRow(isPrimary: boolean): VendorFormRow {
  return { key: crypto.randomUUID(), id: null, name: '', phone: '', is_primary: isPrimary }
}

export function toVendorPayload(row: VendorFormRow): VendorPayload {
  return { name: row.name.trim(), phone: normalizePhone(row.phone), is_primary: row.is_primary }
}

/** description only when filled (the backend treats empty as "not informed"); phones with digits only. */
export function toCreatePayload(values: SupplierFormValues): CreateSupplierPayload {
  const description = values.description.trim()
  return {
    name: values.name.trim(),
    ...(description ? { description } : {}),
    vendors: values.vendors.map(toVendorPayload),
  }
}

/**
 * API error path → key of the form: 'name', 'description', 'vendors' or 'vendors[i].name|phone'.
 * null for a path the form does not show (Purchasing 02 §8.3; the edit form reuses it).
 */
export function toFormField(apiField: string): string | null {
  if (apiField === 'name' || apiField === 'description' || apiField === 'vendors') return apiField
  const match = /^vendors\.(\d+)\.(name|phone)$/.exec(apiField)
  return match ? `vendors[${match[1]}].${match[2]}` : null
}

/** Supplier of the API → values of the edit form (Purchasing 03 §7). */
export function toEditValues(supplier: Supplier): SupplierEditValues {
  return {
    name: supplier.name,
    description: supplier.description ?? '',
    is_active: supplier.is_active,
    vendors: supplier.vendors.map((vendor) => ({
      key: crypto.randomUUID(),
      id: vendor.id,
      name: vendor.name,
      phone: formatPhone(vendor.phone),
      is_primary: vendor.is_primary,
    })),
  }
}

interface NormalizedVendor {
  id: string | null
  name: string
  phone: string
  is_primary: boolean
}

interface NormalizedEdit {
  name: string
  description: string
  is_active: boolean
  vendors: NormalizedVendor[]
}

/** Trimmed name and description, vendors without the local key and with digit-only phones: the form to compare. */
export function normalizeEditValues(values: SupplierEditValues): NormalizedEdit {
  return {
    name: values.name.trim(),
    description: values.description.trim(),
    is_active: values.is_active,
    vendors: values.vendors.map((row) => ({
      id: row.id,
      name: row.name.trim(),
      phone: normalizePhone(row.phone),
      is_primary: row.is_primary,
    })),
  }
}

/** Added, removed or edited (name, phone or primary) vendors: one change each (Purchasing 03 §8.3). */
function vendorChanges(baseline: NormalizedVendor[], current: NormalizedVendor[]): number {
  const before = new Map(baseline.flatMap((vendor) => (vendor.id ? [[vendor.id, vendor] as const] : [])))
  const keptIds = new Set(current.flatMap((vendor) => (vendor.id ? [vendor.id] : [])))
  let changes = current.filter((vendor) => vendor.id === null).length
  changes += baseline.filter((vendor) => vendor.id && !keptIds.has(vendor.id)).length
  for (const vendor of current) {
    const old = vendor.id ? before.get(vendor.id) : undefined
    if (old && (old.name !== vendor.name || old.phone !== vendor.phone || old.is_primary !== vendor.is_primary)) changes++
  }
  return changes
}

/** Pending changes: zero means the form is clean. `itemOperations` is the count of the Purchasing 04. */
export function countChanges(baseline: SupplierEditValues, current: SupplierEditValues, itemOperations = 0): number {
  const before = normalizeEditValues(baseline)
  const now = normalizeEditValues(current)
  let count = itemOperations
  if (before.name !== now.name) count++
  if (before.description !== now.description) count++
  if (before.is_active !== now.is_active) count++
  return count + vendorChanges(before.vendors, now.vendors)
}

/** Body of the single save: only what changed, `vendors` as the whole list, the token always (D2). */
export function buildUpdatePayload(
  baseline: SupplierEditValues,
  current: SupplierEditValues,
  expectedUpdatedAt: string,
  items?: SupplierItemsBlock,
): UpdateSupplierPayload {
  const before = normalizeEditValues(baseline)
  const now = normalizeEditValues(current)
  const payload: UpdateSupplierPayload = { expected_updated_at: expectedUpdatedAt }
  if (before.name !== now.name) payload.name = now.name
  if (before.description !== now.description) payload.description = now.description === '' ? null : now.description
  if (before.is_active !== now.is_active) payload.is_active = now.is_active
  if (vendorChanges(before.vendors, now.vendors) > 0) {
    payload.vendors = now.vendors.map((vendor) => ({
      ...(vendor.id ? { id: vendor.id } : {}),
      name: vendor.name,
      phone: vendor.phone,
      is_primary: vendor.is_primary,
    }))
  }
  if (items && (items.link.length || items.set_price.length || items.unlink.length)) payload.items = items
  return payload
}

/** A copy of the form values; structuredClone cannot copy Vue's reactive proxies. */
export function cloneEditValues(values: SupplierEditValues): SupplierEditValues {
  return { ...values, vendors: values.vendors.map((row) => ({ ...row })) }
}

// --- items and prices (Purchasing 04 §8.3) ------------------------------------------------------

/** "24.5000", "l" → "R$ 24,50 / L": two places at least, up to four when the price uses them. */
export function formatUnitPrice(price: string, unit: SupplierItemRef['unit']): string {
  return `R$ ${formatDecimal(price, { minPlaces: 2, maxPlaces: 4 })} / ${UNIT_LABELS[unit]}`
}

/** "SKU LT-014 · Laticínios", or only the category without a SKU. */
export function itemMeta(item: SupplierItemRef): string {
  return item.sku ? `SKU ${item.sku} · ${item.category_name}` : item.category_name
}

/** Date and origin of the last price change; null without a price. */
export function priceUpdateText(row: SupplierItem): { date: string; source: string } | null {
  if (row.price === null || !row.price_updated_at || !row.price_source) return null
  return { date: formatDate(row.price_updated_at), source: PRICE_SOURCE_LABELS[row.price_source] }
}

export function itemsNoun(total: number): string {
  return total === 1 ? 'insumo' : 'insumos'
}

export function pendingOperations(changes: PendingItemChanges): number {
  return changes.link.length + changes.setPrice.length + changes.unlink.length
}

/** The items block of the single save, only with what exists, and the ids in the order sent. */
export function toItemsBlock(changes: PendingItemChanges): { block: SupplierItemsBlock | undefined; index: ItemsBlockIndex } {
  const index: ItemsBlockIndex = {
    link: changes.link.map((pending) => pending.item.id),
    set_price: changes.setPrice.map((pending) => pending.itemId),
    unlink: changes.unlink.map((pending) => pending.itemId),
  }
  if (pendingOperations(changes) === 0) return { block: undefined, index }
  return {
    block: {
      // A link without a price omits `price`: the backend reads None
      link: changes.link.map((pending) => ({ item_id: pending.item.id, ...(pending.price !== null ? { price: pending.price } : {}) })),
      set_price: changes.setPrice.map((pending) => ({ item_id: pending.itemId, price: pending.price })),
      unlink: index.unlink,
    },
    index,
  }
}

/** `items.{block}.{i}...` of the API → item id → message. Other paths are ignored. */
export function toItemErrors(fields: Record<string, string>, index: ItemsBlockIndex): Record<string, string> {
  const errors: Record<string, string> = {}
  for (const [path, message] of Object.entries(fields)) {
    const match = /^items\.(link|set_price|unlink)\.(\d+)/.exec(path)
    const itemId = match ? index[match[1] as keyof ItemsBlockIndex][Number(match[2])] : undefined
    if (itemId && !errors[itemId]) errors[itemId] = message
  }
  return errors
}

/** The item count the card shows: the server's plus the pending links minus the pending unlinks. */
export function effectiveItemCount(itemCount: number, changes: PendingItemChanges): number {
  return itemCount + changes.link.length - changes.unlink.length
}

// --- the draft of a purchase (Purchasing 06 §8.3) -------------------------------------------------

type DisplayUnit = DraftLine['item']['unit']
const UNIT_KEYS = ['kg', 'g', 'l', 'ml', 'un'] as const

/** 'unit:kg' -> { unit: 'kg' }; 'package:<id>' -> { package_id }. */
export function measureOf(measure: string): { unit: string } | { package_id: string } {
  return measure.startsWith('package:') ? { package_id: measure.slice('package:'.length) } : { unit: measure.slice('unit:'.length) }
}

/** The quantity typed in the display unit of the item, 3 places; null while blank or not a number. */
export function quantityDisplay(quantity: string, measure: string, item: { unit: DisplayUnit }, packages: PackageRef[] | null): string | null {
  const text = quantity.trim()
  if (!/^\d+(\.\d+)?$/.test(text)) return null
  const target = UNIT_RATIO_TO_BASE[item.unit]
  const found = measureOf(measure)
  const factor = 'unit' in found ? UNIT_RATIO_TO_BASE[found.unit as (typeof UNIT_KEYS)[number]] : packages?.find((each) => each.id === found.package_id)?.factor
  if (factor === undefined) return null
  const base = multiplyDecimal(text, factor, 4)
  // display = base / ratio of the item: 1 or 1000, so a product by 1 or 0.001
  return multiplyDecimal(base, target === '1000' ? '0.001' : '1', 3)
}

/** quantity × reference price, 2 places half up; null without either. */
export function estimateLine(quantityInDisplay: string | null, referencePrice: string | null): string | null {
  if (quantityInDisplay === null || referencePrice === null) return null
  return multiplyDecimal(quantityInDisplay, referencePrice, 2)
}

export function lineEstimate(line: DraftLine): string | null {
  return estimateLine(quantityDisplay(line.quantity, line.measure, line.item, line.packages), line.referencePrice)
}

/** The footer of the items card: the sum of the estimates and how many lines have no price. */
export function draftTotals(lines: DraftLine[]): { total: string; withoutPrice: number } {
  let total = '0.00'
  let withoutPrice = 0
  for (const line of lines) {
    if (line.referencePrice === null) withoutPrice += 1
    const estimate = lineEstimate(line)
    if (estimate !== null) total = addDecimal(total, estimate, 2)
  }
  return { total, withoutPrice }
}

const DAY_MONTH = new Intl.DateTimeFormat('pt-BR', { day: '2-digit', month: '2-digit' })

/** True while the quantity is blank or not above zero: the line still needs a quantity (Purchasing 17 D4). */
const isBlankQuantity = (quantity: string): boolean => !/^\d+(\.\d+)?$/.test(quantity.trim()) || Number(quantity) === 0

/** How many lines still have a blank (or zero) quantity: the footer's "N com quantidade zerada". */
export function blankQuantityCount(lines: DraftLine[]): number {
  return lines.filter((each) => isBlankQuantity(each.quantity)).length
}

/** "8 kg" | "1 cx 6 L" with the detail "= 6 L" (the display unit); a blank quantity reads "0 kg" with `blank: true`. */
export function quantityText(line: DraftLine): { main: string; detail: string | null; blank: boolean } {
  const quantity = line.quantity.trim()
  if (isBlankQuantity(quantity)) return { main: `0 ${UNIT_LABELS[line.item.unit]}`, detail: null, blank: true }
  const shown = formatDecimal(quantity)
  const found = measureOf(line.measure)
  if ('unit' in found) return { main: `${shown} ${UNIT_LABELS[found.unit as (typeof UNIT_KEYS)[number]]}`, detail: null, blank: false }
  const name = line.packages?.find((each) => each.id === found.package_id)?.name ?? 'embalagem'
  const display = quantityDisplay(line.quantity, line.measure, line.item, line.packages)
  return { main: `${shown} ${name}`, detail: display === null ? null : `= ${formatDecimal(display)} ${UNIT_LABELS[line.item.unit]}`, blank: false }
}

/** "~2 dias · 20/12" (today + coverage); urgent under 7 days; null without a consumption base. */
export function forecastText(stock: LineStock | null, now: Date): { text: string; urgent: boolean } | null {
  if (stock === null || stock.coverage_days === null) return null
  const days = Number(stock.coverage_days)
  const date = new Date(now.getTime() + days * 86_400_000)
  const rounded = Math.round(days)
  return { text: `~${rounded} ${rounded === 1 ? 'dia' : 'dias'} · ${DAY_MONTH.format(date)}`, urgent: compareDecimal(stock.coverage_days, '7') < 0 }
}

/** "R$ 5,20/kg · 09/12" or "Sem compra". */
export function lastPurchaseText(last: DraftLine['lastPurchase'], unit: DisplayUnit): string {
  if (last === null) return 'Sem compra'
  return `${formatMoney(last.unit_price)}/${UNIT_LABELS[unit]} · ${DAY_MONTH.format(new Date(last.date))}`
}

/** "Hortifrúti São José — R$ 5,20/kg" or "… — sem preço". */
export function supplierOptionLabel(option: ItemSupplier): string {
  const price = option.price === null ? 'sem preço' : `${formatMoney(option.price)}/${UNIT_LABELS[option.unit]}`
  return `${option.supplier.name} — ${price}`
}

/** "R$ 5,20/kg · do fornecedor" or "· da última compra"; "Sem preço" without one. */
export function referenceText(price: string | null, source: DraftLine['referenceSource'], unit: DisplayUnit): string {
  if (price === null || source === null) return 'Sem preço'
  return `${formatMoney(price)}/${UNIT_LABELS[unit]} · ${source === 'supplier' ? 'do fornecedor' : 'da última compra'}`
}

/** A search result becomes a line: blank quantity, the display unit and the suggested supplier (D8). */
export function lineFromOption(option: PurchaseItemOption): DraftLine {
  return {
    key: option.item.id,
    item: option.item,
    category: option.category,
    quantity: '',
    measure: `unit:${option.item.unit}`,
    supplierId: option.suggested_supplier?.id ?? null,
    supplierName: option.suggested_supplier?.name ?? null,
    referencePrice: option.reference_price,
    referenceSource: option.reference_source,
    packages: option.packages,
    stock: { balance: option.balance, projected_balance: option.projected_balance, daily_consumption: option.daily_consumption, coverage_days: option.coverage_days },
    lastPurchase: option.last_purchase ? { unit_price: option.last_purchase.unit_price, date: option.last_purchase.date } : null,
    lastPurchasePrice: option.last_purchase_price,
  }
}

/** A list item becomes a line (Purchasing 11 §6.3): blank quantity, the display unit, the list's supplier when usable. */
export function lineFromListItem(item: PurchaseListItem): DraftLine {
  const usable = item.problem === null
  return {
    key: item.item.id,
    item: item.item,
    category: item.category,
    quantity: '', // "0 kg" on screen (D4); the form refuses to save it
    measure: `unit:${item.item.unit}`,
    supplierId: usable ? (item.supplier?.id ?? null) : null,
    supplierName: usable ? (item.supplier?.name ?? null) : null,
    referencePrice: item.reference_price, // with supplier_unavailable, the API already gives the last purchase's price
    referenceSource: item.reference_source,
    packages: item.packages,
    stock: { balance: item.balance, projected_balance: item.projected_balance, daily_consumption: item.daily_consumption, coverage_days: item.coverage_days },
    lastPurchase: item.last_purchase ? { unit_price: item.last_purchase.unit_price, date: item.last_purchase.date } : null,
    lastPurchasePrice: item.last_purchase?.unit_price ?? null,
  }
}

/** The seed of the editor: the list's name and description and the lines of the active items, in the list's order. */
export function draftFromList(list: PurchaseListDetail): { values: PurchaseDraftValues; leftOut: number } {
  const active = [...list.items].filter((each) => each.problem !== 'item_inactive').sort((a, b) => a.position - b.position)
  return {
    values: { name: list.name, description: list.description ?? '', lines: active.map(lineFromListItem) },
    leftOut: list.items.length - active.length,
  }
}

/** The suggestions that are not in the purchase yet, in the order of the API (D1). */
export function visibleRecommendations(items: Recommendation[], lineItemIds: string[]): Recommendation[] {
  const inPurchase = new Set(lineItemIds)
  return items.filter((each) => !inPurchase.has(each.item.id))
}

/** One badge per row (D2): "Acaba em ~N dias" with the forecast date, else "Abaixo do mínimo" with the minimum (D3). */
export function forecastBadge(rec: Recommendation, generatedAt: string): { label: string; detail: string } {
  if (rec.reasons.includes('coverage')) {
    const days = Number(rec.coverage_days)
    const rounded = Math.round(days)
    const date = DAY_MONTH.format(new Date(new Date(generatedAt).getTime() + days * 86_400_000))
    const label = days < 1 ? 'Acaba em menos de 1 dia' : `Acaba em ~${rounded} ${rounded === 1 ? 'dia' : 'dias'}`
    return { label, detail: `previsão ${date}` }
  }
  const minimum = rec.min_stock === null ? '' : formatUnitQuantity(rec.min_stock, rec.item.unit)
  return { label: 'Abaixo do mínimo', detail: `mínimo ${minimum}`.trim() }
}

/** "5,66 kg": two decimals; the unit "un" is never a fraction ("6 un"). */
export function formatUnitQuantity(value: string, unit: keyof typeof UNIT_LABELS): string {
  const places = unit === 'un' ? 0 : 2
  return `${formatDecimal(value, { minPlaces: places, maxPlaces: places })} ${UNIT_LABELS[unit]}`
}

/** "3,70 kg/dia". */
export function dailyText(rec: Recommendation): string {
  return `${formatUnitQuantity(rec.daily_consumption, rec.item.unit)}/dia`
}

/** A suggestion becomes a line: blank quantity, the display unit, the suggested supplier; packages unknown (D7). */
export function lineFromRecommendation(rec: Recommendation): DraftLine {
  return {
    key: rec.item.id,
    item: rec.item,
    category: rec.category,
    quantity: '',
    measure: `unit:${rec.item.unit}`,
    supplierId: rec.suggested_supplier?.id ?? null,
    supplierName: rec.suggested_supplier?.name ?? null,
    referencePrice: null,
    referenceSource: null,
    packages: null,
    stock: {
      balance: rec.balance,
      projected_balance: rec.projected_balance,
      daily_consumption: rec.daily_consumption,
      coverage_days: rec.coverage_days,
    },
    lastPurchase: null,
    lastPurchasePrice: null,
  }
}

/** A saved line becomes a form line. */
export function lineFromItem(item: PurchaseItem): DraftLine {
  return {
    key: item.item.id,
    item: item.item,
    category: item.category,
    quantity: item.quantity,
    measure: item.package ? `package:${item.package.id}` : `unit:${item.unit ?? item.item.unit}`,
    supplierId: item.supplier?.id ?? null,
    supplierName: item.supplier?.name ?? null,
    referencePrice: item.reference_price,
    referenceSource: item.reference_source,
    packages: item.packages ?? (item.package ? [item.package] : []),
    stock: item.stock,
    lastPurchase: item.last_purchase,
    lastPurchasePrice: item.last_purchase?.unit_price ?? null,
  }
}

/** The price of a line when its supplier changes: the supplier's own, else the last purchase (decision 11), else none. */
export function priceForSupplier(line: DraftLine, supplier: ItemSupplier | null): Pick<DraftLine, 'referencePrice' | 'referenceSource'> {
  if (supplier?.price != null) return { referencePrice: supplier.price, referenceSource: 'supplier' }
  if (line.lastPurchasePrice !== null) return { referencePrice: line.lastPurchasePrice, referenceSource: 'last_purchase' }
  return { referencePrice: null, referenceSource: null }
}

export function toItemsBody(lines: DraftLine[]): PurchaseItemRequest[] {
  return lines.map((line) => ({
    item_id: line.item.id,
    quantity: line.quantity.trim(),
    ...measureOf(line.measure),
    supplier_id: line.supplierId,
  }))
}

export function toCreateBody(values: PurchaseDraftValues, sourceListId: string | null = null): CreatePurchaseBody {
  const description = values.description.trim()
  return {
    name: values.name.trim(),
    ...(description ? { description } : {}),
    items: toItemsBody(values.lines as DraftLine[]),
    ...(sourceListId ? { source_list_id: sourceListId } : {}),
  }
}

const lineSignature = (line: DraftLine) => `${line.key}|${line.quantity.trim()}|${line.measure}|${line.supplierId ?? ''}`
const linesChanged = (values: PurchaseDraftValues, baseline: PurchaseDraftValues) =>
  values.lines.map((line) => lineSignature(line as DraftLine)).join(';') !== baseline.lines.map((line) => lineSignature(line as DraftLine)).join(';')

/** The token and only what changed; `items` is always the whole list when a line changed (Purchasing 02 D1). */
export function toUpdateBody(values: PurchaseDraftValues, baseline: PurchaseDraftValues, expectedUpdatedAt: string): UpdatePurchaseBody {
  const body: UpdatePurchaseBody = { expected_updated_at: expectedUpdatedAt }
  if (values.name.trim() !== baseline.name.trim()) body.name = values.name.trim()
  if (values.description.trim() !== baseline.description.trim()) body.description = values.description.trim() || null
  if (linesChanged(values, baseline)) body.items = toItemsBody(values.lines as DraftLine[])
  return body
}

/** The changes behind "Alterações não salvas": name, description and each line added, removed or changed. */
export function countDraftChanges(values: PurchaseDraftValues, baseline: PurchaseDraftValues): number {
  let count = 0
  if (values.name.trim() !== baseline.name.trim()) count += 1
  if (values.description.trim() !== baseline.description.trim()) count += 1
  const before = new Map(baseline.lines.map((line) => [line.key, lineSignature(line as DraftLine)]))
  const now = new Map(values.lines.map((line) => [line.key, lineSignature(line as DraftLine)]))
  for (const [key, signature] of now) if (before.get(key) !== signature) count += 1
  for (const key of before.keys()) if (!now.has(key)) count += 1
  return count
}

const LINE_FIELD = { item_id: 'item', quantity: 'quantity', unit: 'measure', package_id: 'measure', supplier_id: 'supplierId' } as const

/** 'items.2.supplier_id' -> 'lines.2.supplierId'; 'name' stays. Errors of another shape are dropped. */
export function toLineErrors(fields: Record<string, string>): Record<string, string> {
  const errors: Record<string, string> = {}
  for (const [path, message] of Object.entries(fields)) {
    const match = /^items\.(\d+)\.(\w+)$/.exec(path)
    if (match) {
      const mapped = LINE_FIELD[match[2] as keyof typeof LINE_FIELD]
      if (mapped && !errors[`lines.${match[1]}.${mapped}`]) errors[`lines.${match[1]}.${mapped}`] = message
    } else if (path === 'name' || path === 'description') {
      errors[path] = message
    } else if (path === 'items') {
      errors.lines = message
    }
  }
  return errors
}

// --- Receiving (Purchasing 08 §8.3) ------------------------------------------------------------

/** "{DD}/{MM}" of an instant. */
const dayMonth = (iso: string): string => DAY_MONTH.format(new Date(iso))

/** The key of a Pedido: its supplier id, or 'none' for "Sem fornecedor". */
export const orderKey = (order: SupplierOrder): string => order.supplier?.id ?? 'none'

/** Pending first (partial, then awaiting; "Sem fornecedor" last in each), then delivered, then cancelled (D8). */
export function sortOrders(orders: SupplierOrder[]): SupplierOrder[] {
  const rank = (order: SupplierOrder): number => {
    const base = { partial: 0, awaiting: 2, delivered: 4, cancelled: 5 }[order.status]
    return order.status === 'partial' || order.status === 'awaiting' ? base + (order.supplier === null ? 1 : 0) : base
  }
  return orders
    .map((order, index) => ({ order, index }))
    .sort((a, b) => rank(a.order) - rank(b.order) || a.index - b.index)
    .map(({ order }) => order)
}

/** "3 de 8 insumos recebidos": cancelled lines are out of the total. */
export function receiveProgress(purchase: Purchase): { received: number; total: number; pending: number; ordersToReceive: number } {
  const live = purchase.items.filter((each) => each.status !== 'cancelled')
  const received = live.filter((each) => each.status === 'received').length
  return {
    received,
    total: live.length,
    pending: live.length - received,
    ordersToReceive: purchase.orders.filter((order) => order.pending_count > 0).length,
  }
}

/** The lines of a Pedido: the pending ones and the received ones, by position. */
export function orderLines(purchase: Purchase, order: SupplierOrder): { pending: PurchaseItem[]; received: PurchaseItem[] } {
  const ids = new Set(order.item_ids)
  const mine = purchase.items.filter((each) => ids.has(each.id)).sort((a, b) => a.position - b.position)
  return { pending: mine.filter((each) => each.status === 'pending'), received: mine.filter((each) => each.status === 'received') }
}

/** The lines with a receipt in the delivery, active or reversed: a cancelled receipt stays visible in its delivery (D8). */
export function deliveryLinesWithTrail(purchase: Purchase, delivery: Delivery): PurchaseItem[] {
  return purchase.items.filter((each) => each.receipts.some((receipt) => receipt.delivery_id === delivery.id))
}

/** "H-012 · não veio na entrega de 18/12", or only the SKU. */
export function pendingNote(item: PurchaseItem): string {
  const missed = item.missed_delivery ? `não veio na entrega de ${dayMonth(item.missed_delivery.received_at)}` : null
  const text = [item.item.sku, missed].filter(Boolean).join(' · ')
  return text.charAt(0).toUpperCase() + text.slice(1)
}

/** "Pendente" (amber) after a missed delivery, "Aguardando" (neutral) before any. */
export function pendingBadge(item: PurchaseItem): { label: 'Pendente' | 'Aguardando'; tone: 'amber' | 'neutral' } {
  return item.missed_delivery ? { label: 'Pendente', tone: 'amber' } : { label: 'Aguardando', tone: 'neutral' }
}

/** "Entrega de 18/12/2026 às 14:40". */
export function deliveryTitle(delivery: Delivery): string {
  return `Entrega de ${formatDateTime(delivery.received_at)}`
}

/** "Entregue em 17/12/2026 às 09:10 · por Marina Lopes"; with two or more: "2 entregas · última em …". */
export function deliveredText(order: SupplierOrder): string {
  const done = order.deliveries.filter((each) => each.received_count > 0)
  const list = done.length > 0 ? done : order.deliveries
  const last = list[list.length - 1]
  if (!last) return ''
  if (list.length > 1) return `${list.length} entregas · última em ${formatDateTime(last.received_at)}`
  return `Entregue em ${formatDateTime(last.received_at)} · por ${last.received_by_name}`
}

/** The local day "DD/MM/AAAA" and time "HH:MM" typed → the instant; null when not a real date or time. Copy of the movements one. */
export function toInstant(date: string, time: string): Date | null {
  const day = /^(\d{2})\/(\d{2})\/(\d{4})$/.exec(date)
  const clock = /^(\d{2}):(\d{2})$/.exec(time)
  if (!day || !clock) return null
  const [dd, mm, yyyy] = [Number(day[1]), Number(day[2]), Number(day[3])]
  const [hours, minutes] = [Number(clock[1]), Number(clock[2])]
  if (hours > 23 || minutes > 59) return null
  const instant = new Date(yyyy, mm - 1, dd, hours, minutes)
  if (instant.getDate() !== dd || instant.getMonth() !== mm - 1) return null // 31/02 rolls over
  return instant
}

/** "03/12/2026" and "14:20" of now, in the browser's time zone (the masked fields). */
export function nowParts(now: Date = new Date()): { date: string; time: string } {
  const pad = (value: number) => String(value).padStart(2, '0')
  return {
    date: `${pad(now.getDate())}/${pad(now.getMonth() + 1)}/${now.getFullYear()}`,
    time: `${pad(now.getHours())}:${pad(now.getMinutes())}`,
  }
}

/** The body of a delivery: every pending line of the Pedido, each one in `received` or `missed` (D1). */
export function toDeliveryBody(
  order: SupplierOrder,
  items: PurchaseItem[],
  lines: DeliveryLineValues[],
  when: { date: string; time: string },
  withoutSupplier: boolean,
): ReceiveDeliveryBody {
  const received: ReceiveDeliveryBody['received'] = []
  const missed: string[] = []
  lines.forEach((line, index) => {
    const item = items[index]!
    if (line.missed) {
      missed.push(item.id)
      return
    }
    received.push({
      purchase_item_id: item.id,
      quantity: line.quantity.trim(),
      ...(item.package ? { package_id: item.package.id } : { unit: item.unit ?? item.item.unit }),
      total_value: line.totalValue.trim(),
    })
  })
  return {
    supplier_id: order.supplier?.id ?? null,
    received,
    missed,
    received_at: (toInstant(when.date, when.time) ?? new Date()).toISOString(),
    without_supplier: withoutSupplier,
  }
}

/** The sum of the paid values of the lines that came. */
export function deliveryTotal(lines: DeliveryLineValues[]): string {
  return lines.reduce((total, line) => (line.missed || !/^\d+(\.\d+)?$/.test(line.totalValue.trim()) ? total : addDecimal(total, line.totalValue.trim(), 2)), '0.00')
}

const LINE_FIELD_OF_API: Record<string, string> = {
  quantity: 'quantity',
  unit: 'quantity',
  package_id: 'quantity',
  total_value: 'totalValue',
  purchase_item_id: 'item',
}

/**
 * An API error of a delivery → where the screen shows it (§6.3). `sentIds` are the `purchase_item_id` of `received`,
 * in the order sent: `received.1.total_value` is the second line SENT, not the second pending one.
 */
export function toDeliveryErrors(error: ApiError, sentIds: string[]): DeliveryFeedback {
  const feedback: DeliveryFeedback = {
    modal: null,
    card: null,
    lines: {},
    when: null,
    supplierProblem: null,
    mismatch: false,
    notPlaced: false,
    notFound: false,
    problemItemId: null,
  }
  for (const [path, message] of Object.entries(error.fields)) {
    const match = /^received\.(\d+)\.(\w+)$/.exec(path)
    const itemId = match ? sentIds[Number(match[1])] : undefined
    const field = match ? LINE_FIELD_OF_API[match[2]!] : undefined
    if (itemId && field) feedback.lines[itemId] = { ...feedback.lines[itemId], [field]: message }
    else if (path === 'received_at') feedback.when = message
  }
  const hasLines = Object.keys(feedback.lines).length > 0
  switch (error.code) {
    case 'DELIVERY_ITEMS_MISMATCH':
    case 'DELIVERY_EMPTY':
      feedback.card = error.message
      feedback.mismatch = error.code === 'DELIVERY_ITEMS_MISMATCH'
      return feedback
    case 'PURCHASE_NOT_PLACED':
      feedback.notPlaced = true
      return feedback
    case 'PURCHASE_NOT_FOUND':
      feedback.notFound = true
      return feedback
    case 'SUPPLIER_NOT_LINKED':
      feedback.supplierProblem = 'not_linked'
      feedback.problemItemId = Object.keys(feedback.lines)[0] ?? null
      return feedback
    case 'SUPPLIER_INACTIVE':
      feedback.supplierProblem = 'inactive'
      return feedback
    case 'RECEIVED_AT_IN_FUTURE':
      feedback.when ??= error.message
      return feedback
  }
  if (!hasLines && feedback.when === null) feedback.modal = error.message
  return feedback
}

/** "8 kg" or "1 saco 25 kg": the quantity of a line as ordered. */
export function itemQuantityText(item: PurchaseItem): string {
  const shown = formatDecimal(item.quantity)
  if (item.package) return `${shown} ${item.package.name}`
  return `${shown} ${UNIT_LABELS[item.unit ?? item.item.unit]}`
}

/** "8 kg" or "1 saco 25 kg": what a receipt took in, as typed. */
export function receiptQuantityText(receipt: { quantity: string; unit: Receipt['unit']; package: Receipt['package'] }, fallbackUnit: DisplayUnit): string {
  const shown = formatDecimal(receipt.quantity)
  if (receipt.package) return `${shown} ${receipt.package.name}`
  return `${shown} ${UNIT_LABELS[receipt.unit ?? fallbackUnit]}`
}

/** g, ml, un and packages take whole numbers. */
export function deliveryLineShape(item: PurchaseItem): { whole: boolean; noun: string } {
  if (item.package) return { whole: true, noun: 'embalagens' }
  const unit = item.unit ?? item.item.unit
  return { whole: unit === 'g' || unit === 'ml' || unit === 'un', noun: UNIT_LABELS[unit] }
}

// --- Closing and adjusting (Purchasing 09 §8.3) ---------------------------------------------------------

/** The pending lines with the supplier name, for the "Concluir compra" dialog. */
export function pendingLines(purchase: Purchase): { item: PurchaseItem; supplierName: string }[] {
  return purchase.items.filter((each) => each.status === 'pending').map((item) => ({ item, supplierName: item.supplier?.name ?? 'Sem fornecedor' }))
}

/** "Concluir compra" exists while the purchase waits for deliveries and something is pending. */
export function canClose(purchase: Purchase): boolean {
  return purchase.status === 'placed' && purchase.items.some((each) => each.status === 'pending')
}

/** "Cancelar compra": visible when placed or completed, enabled without an active receipt (decision 18). */
export function canCancel(purchase: Purchase): { visible: boolean; enabled: boolean } {
  const visible = purchase.status === 'placed' || purchase.status === 'completed'
  return { visible, enabled: visible && purchase.active_receipts === 0 }
}

/** The lines cancelled by "Concluir compra": cancelled and never received. */
export function closedPendingLines(purchase: Purchase): PurchaseItem[] {
  return purchase.items.filter((each) => each.status === 'cancelled' && each.receipts.length === 0)
}

/** "Corrigido em 19/12 · antes 2 kg por R$ 70,00": the receipt that the active one replaced. */
export function correctionNote(item: PurchaseItem): string | null {
  const active = item.receipt
  if (!active || active.replaces_receipt_id === null) return null
  const before = item.receipts.find((each) => each.id === active.replaces_receipt_id)
  if (!before) return null
  return `Corrigido em ${dayMonth(active.created_at)} · antes ${receiptQuantityText(before, item.item.unit)} por ${formatMoney(before.total_value)}`
}

/** "Recebimento cancelado · {motivo}" (reversed receipt) or "Cancelado · {motivo}" (pending cancelled by the close). */
export function cancelledNote(item: PurchaseItem): string | null {
  if (item.status !== 'cancelled') return null
  const reversed = [...item.receipts].reverse().find((each) => each.status === 'reversed')
  if (item.receipt === null && reversed) return `Recebimento cancelado · ${reversed.reversal_reason ?? item.cancel_reason ?? ''}`.replace(/ · $/, '')
  return `Cancelado · ${item.cancel_reason ?? ''}`.replace(/ · $/, '')
}

/** The notice under the header of a closed purchase; null when the badge and the subtitle already say it. */
export function closedNotice(purchase: Purchase): { tone: 'neutral'; text: string } | null {
  if (purchase.status === 'cancelled' && purchase.cancelled_at) {
    const by = purchase.cancelled_by_name ? ` por ${purchase.cancelled_by_name}` : ''
    const why = purchase.cancel_reason ? `: ${purchase.cancel_reason}` : ''
    return { tone: 'neutral', text: `Compra cancelada em ${formatDate(purchase.cancelled_at)}${by}${why}` }
  }
  if (purchase.status === 'completed' && purchase.completed_at) {
    const cancelled = closedPendingLines(purchase)
    if (cancelled.length === 0) return null
    const many = cancelled.length > 1
    const why = cancelled[0]!.cancel_reason ? `: ${cancelled[0]!.cancel_reason}` : ''
    return {
      tone: 'neutral',
      text: `Compra concluída em ${formatDate(purchase.completed_at)}. ${cancelled.length} ${many ? 'insumos pendentes foram cancelados' : 'insumo pendente foi cancelado'}${why}`,
    }
  }
  return null
}

const GONE_CODES = new Set([
  'PURCHASE_ALREADY_CANCELLED',
  'PURCHASE_NOT_PLACED',
  'PURCHASE_ITEM_CANCELLED',
  'ITEM_NOT_RECEIVED',
  'PURCHASE_ITEM_NOT_FOUND',
  'MOVEMENT_ALREADY_REVERSED',
])
const ACTION_FIELD: Record<string, string> = { reason: 'reason', password: 'password', quantity: 'quantity', total_value: 'totalValue' }

/** An API error of a closing or adjusting action → where the dialog shows it (§6.2). */
export function toActionFeedback(error: ApiError): ActionFeedback {
  const feedback: ActionFeedback = { alert: null, fields: {}, gone: null, supplierProblem: false, notFound: false }
  for (const [path, message] of Object.entries(error.fields)) {
    const field = ACTION_FIELD[path]
    if (field) feedback.fields[field] = message
  }
  if (GONE_CODES.has(error.code)) {
    feedback.gone = error.message
  } else if (error.code === 'PURCHASE_NOT_FOUND') {
    feedback.notFound = true
  } else if (error.code === 'INVALID_PASSWORD') {
    feedback.fields.password ??= error.message
  } else if (error.code === 'SUPPLIER_NOT_LINKED' || error.code === 'SUPPLIER_INACTIVE') {
    feedback.supplierProblem = true
    feedback.alert = error.message
  } else if (Object.keys(feedback.fields).length === 0) {
    feedback.alert = error.message
  }
  return feedback
}

/** The body of a correction: the unit or package of the active receipt, no `received_at` (D5). */
export function toCorrectBody(
  receipt: NonNullable<PurchaseItem['receipt']>,
  form: { quantity: string; totalValue: string; withoutSupplier: boolean; reason: string; password: string },
  itemUnit: DisplayUnit,
  lineHasSupplier: boolean,
): CorrectReceiptBody {
  return {
    quantity: form.quantity.trim(),
    ...(receipt.package ? { package_id: receipt.package.id } : { unit: receipt.unit ?? itemUnit }),
    total_value: form.totalValue.trim(),
    // The receipt came without supplier on a line that has one: it keeps coming without
    without_supplier: form.withoutSupplier || (receipt.supplier === null && lineHasSupplier),
    reason: form.reason.trim(),
    password: form.password, // as typed, never trimmed
  }
}

// --- purchase lists (Purchasing 15 §8.3) ----------------------------------------------------------

/** "YYYY-MM-DD" as a day of the calendar: noon UTC, so the browser time zone never shifts it. */
function calendarDay(date: string): Date {
  return new Date(`${date}T12:00:00Z`)
}

/** "21/12" of a calendar day (read at noon UTC, so no time zone moves it). */
const DAY_MONTH_UTC = new Intl.DateTimeFormat('pt-BR', { day: '2-digit', month: '2-digit', timeZone: 'UTC' })

function weekdayShort(date: string): string {
  return WEEKDAY_SHORT[calendarDay(date).getUTCDay()]!
}

/** "A", "A e B" or "A, B e C". */
function joinWithAnd(parts: string[]): string {
  if (parts.length <= 1) return parts.join('')
  return `${parts.slice(0, -1).join(', ')} e ${parts[parts.length - 1]}`
}

/** "Diária" | "Semanal · Seg, Qua e Sáb" (ISO 1 to 7 ascending) | "Quinzenal" | "Mensal · dia 5". */
export function frequencyText(list: Pick<PurchaseListRow, 'frequency' | 'weekdays' | 'month_day'>): string {
  const label = FREQUENCY_LABELS[list.frequency]
  if (list.frequency === 'weekly' && list.weekdays?.length) {
    const days = [...list.weekdays].sort((a, b) => a - b).map((weekday) => WEEKDAY_SHORT[weekday % 7]!)
    return `${label} · ${joinWithAnd(days)}`
  }
  if (list.frequency === 'monthly' && list.month_day !== null) return `${label} · dia ${list.month_day}`
  return label
}

/** "seg, 21/12": the column "Próxima compra" of the list. */
export function nextDateShort(date: string): string {
  return `${weekdayShort(date).toLowerCase()}, ${DAY_MONTH_UTC.format(calendarDay(date))}`
}

function dateWithWeekday(date: string): string {
  return `${weekdayShort(date).toLowerCase()} ${DAY_MONTH_UTC.format(calendarDay(date))}`
}

/**
 * "hoje, sáb 19/12 · depois seg 21/12", "seg 21/12 · depois qua 23/12", "seg 21/12", or null without dates.
 * "hoje" is the server's day (`due_today`), never the browser's clock (Purchasing 15 D2).
 */
export function nextDatesText(list: Pick<PurchaseListRow, 'next_dates' | 'due_today'>): string | null {
  const [first, second] = list.next_dates
  if (!first) return null
  const head = list.due_today ? `hoje, ${dateWithWeekday(first)}` : dateWithWeekday(first)
  return second ? `${head} · depois ${dateWithWeekday(second)}` : head
}

/** "9 kg · 16/12" (the display unit, never a package) or "Sem compras ainda". */
export function listLastPurchaseText(last: PurchaseListItem['last_purchase'], unit: DisplayUnit): string {
  if (last === null) return 'Sem compras ainda'
  return `${formatDecimal(last.quantity_display, { minPlaces: 0, maxPlaces: 3 })} ${UNIT_LABELS[unit]} · ${DAY_MONTH.format(new Date(last.date))}`
}

/** The supplier cell of an item: the name and what is under it; the problem cases read "Sem fornecedor". */
export function listSupplierText(item: Pick<PurchaseListItem, 'supplier' | 'supplier_source' | 'problem'>): { name: string; detail: string | null } {
  const { supplier } = item
  if (supplier === null) return { name: 'Sem fornecedor', detail: null }
  if (item.problem === 'supplier_unavailable') {
    return { name: 'Sem fornecedor', detail: supplier.is_active ? `${supplier.name} não está mais vinculado` : `${supplier.name} está inativo` }
  }
  return { name: supplier.name, detail: item.supplier_source ? SUPPLIER_SOURCE_LABELS[item.supplier_source] : null }
}

/** The warning of an item; an active supplier under `supplier_unavailable` is an unlinked one (D5). */
export function listProblemLabel(item: Pick<PurchaseListItem, 'problem' | 'supplier'>): string | null {
  if (item.problem === 'item_inactive') return LIST_PROBLEM_LABELS.item_inactive
  if (item.problem === 'supplier_unavailable') {
    return item.supplier?.is_active === false ? LIST_PROBLEM_LABELS.supplier_unavailable : LIST_PROBLEM_LABELS.supplier_unlinked
  }
  return null
}

export function listsNoun(count: number): string {
  return count === 1 ? 'lista' : 'listas'
}

/** "Fazer compra" needs at least one item that is not inactive (§9.3). */
export function canMakePurchase(list: Pick<PurchaseListDetail, 'items'>): boolean {
  return list.items.some((item) => item.problem !== 'item_inactive')
}

/** "Concluída · 16/12" or, with `full`, "Concluída · 16/12/2026"; a placed purchase with a receipt reads "Recebendo". */
export function listLastOrderText(last: PurchaseListLastPurchase, full = false): string {
  const label = PURCHASE_STATUS_BADGES[purchaseStatusKey(last)].label
  return `${label} · ${full ? formatDate(last.date) : DAY_MONTH.format(new Date(last.date))}`
}

/** "SKU H-008 · Hortifrúti", or only the category without a SKU. */
export function listItemMeta(item: Pick<PurchaseListItem, 'item' | 'category'>): string {
  return item.item.sku ? `SKU ${item.item.sku} · ${item.category}` : item.category
}


// --- purchase list form (Purchasing 16 §8.3) -------------------------------------------------------

const TODAY_PARTS = new Intl.DateTimeFormat('en-CA', { timeZone: LIST_TIMEZONE, year: 'numeric', month: '2-digit', day: '2-digit' })

/** "YYYY-MM-DD" of the instant in the time zone of the lists (São Paulo): at 01:30 UTC it is still the day before. */
export function localToday(now: Date, timeZone = LIST_TIMEZONE): string {
  const format = timeZone === LIST_TIMEZONE ? TODAY_PARTS : new Intl.DateTimeFormat('en-CA', { timeZone, year: 'numeric', month: '2-digit', day: '2-digit' })
  const parts = Object.fromEntries(format.formatToParts(now).map((part) => [part.type, part.value]))
  return `${parts.year}-${parts.month}-${parts.day}`
}

const DAY_MS = 86_400_000
const dayNumber = (day: string): number => Math.floor(calendarDay(day).getTime() / DAY_MS)
const isoWeekday = (day: string): number => calendarDay(day).getUTCDay() || 7
const daysInMonthOf = (day: string): number => new Date(Date.UTC(Number(day.slice(0, 4)), Number(day.slice(5, 7)), 0)).getUTCDate()
const addDays = (day: string, count: number): string => new Date(calendarDay(day).getTime() + count * DAY_MS).toISOString().slice(0, 10)

/**
 * The days a period filter asks of the API, in the day of São Paulo (inclusive, as `date_from` and `date_to`): "hoje" is
 * today, "7-dias" the last seven days with today, "mes" the first of the month up to today, "personalizado" the picked days.
 * `null` when the filter is the whole period or the custom days are not both there yet.
 */
export function purchasePeriodDays(period: PurchaseFilters['period'], now: Date): { from: string; to: string } | null {
  const today = localToday(now)
  switch (period.preset) {
    case 'hoje':
      return { from: today, to: today }
    case '7-dias':
      return { from: addDays(today, -6), to: today }
    case 'mes':
      return { from: `${today.slice(0, 8)}01`, to: today }
    case 'personalizado':
      return period.start && period.end ? { from: period.start, to: period.end } : null
    default:
      return null
  }
}

export interface ListCalendar {
  frequency: PurchaseListFrequency
  weekdays: number[]
  monthDay: number | null
  startsOn: string | null
}

/**
 * The next dates of the calendar while it is edited: a mirror of the rule of the server (Purchasing 10 §6.4, decision
 * D3), only to show the preview. Never before `startsOn`; `[]` while the calendar is incomplete.
 */
export function previewNextDates(calendar: ListCalendar, today: string, count = 2): string[] {
  const { frequency, weekdays, monthDay, startsOn } = calendar
  if (startsOn === null) return []
  if (frequency === 'weekly' && weekdays.length === 0) return []
  if (frequency === 'monthly' && monthDay === null) return []
  const start = today > startsOn ? today : startsOn
  const found: string[] = []
  for (let offset = 0; offset <= CALENDAR_LOOKAHEAD_DAYS && found.length < count; offset += 1) {
    const day = addDays(start, offset)
    const matches =
      frequency === 'daily' ||
      (frequency === 'weekly' && weekdays.includes(isoWeekday(day))) ||
      (frequency === 'biweekly' && (dayNumber(day) - dayNumber(startsOn)) % BIWEEKLY_DAYS === 0) ||
      (frequency === 'monthly' && Number(day.slice(8, 10)) === Math.min(monthDay!, daysInMonthOf(day)))
    if (matches) found.push(day)
  }
  return found
}

/** The first day, today included, that falls on one of the ISO weekdays; today while none is chosen. */
export function nextWeekdayDate(today: string, weekdays: number[]): string {
  if (weekdays.length === 0) return today
  for (let offset = 0; offset < 7; offset += 1) {
    const day = addDays(today, offset)
    if (weekdays.includes(isoWeekday(day))) return day
  }
  return today
}

/** An item picked in the search, as the table shows it until the save brings the reading of the server (D4). */
export function listItemFromOption(option: PurchaseItemOption, position: number): PurchaseListItem {
  const supplier = option.suggested_supplier
  return {
    id: crypto.randomUUID(),
    position,
    item: option.item,
    category: option.category,
    balance: option.balance,
    packages: option.packages,
    supplier: supplier ? { id: supplier.id, name: supplier.name, is_active: true, primary_vendor: null } : null,
    supplier_source: option.suggested_supplier_source,
    reference_price: option.reference_price,
    reference_source: option.reference_source,
    last_purchase: option.last_purchase,
    problem: null,
    projected_balance: option.projected_balance,
    daily_consumption: option.daily_consumption,
    coverage_days: option.coverage_days,
  }
}

/** A copy by hand: structuredClone rejects the reactive proxies (`purchasing/learn/2026-12-18-vue-reactive-proxies-break-structuredclone.md`). */
export function cloneListValues(values: PurchaseListFormValues): PurchaseListFormValues {
  return {
    ...values,
    weekdays: [...values.weekdays],
    items: values.items.map((each) => ({
      ...each,
      item: { ...each.item },
      packages: each.packages.map((pack) => ({ ...pack })),
      supplier: each.supplier ? { ...each.supplier, primary_vendor: each.supplier.primary_vendor ? { ...each.supplier.primary_vendor } : null } : null,
      last_purchase: each.last_purchase ? { ...each.last_purchase } : null,
    })),
  }
}

/** The form values of a list, or of a new one (`null`: Ativa, weekly with no day, starting today, no items). */
export function toListValues(detail: PurchaseListDetail | null, now: Date): PurchaseListFormValues {
  if (detail === null) {
    return { name: '', description: '', status: 'active', frequency: 'weekly', weekdays: [], monthDay: null, startsOn: localToday(now), startsOnChanged: false, items: [] }
  }
  return cloneListValues({
    name: detail.name,
    description: detail.description ?? '',
    status: detail.status,
    frequency: detail.frequency,
    weekdays: [...(detail.weekdays ?? [])].sort((a, b) => a - b),
    monthDay: detail.month_day,
    startsOn: detail.starts_on,
    startsOnChanged: false,
    items: detail.items,
  })
}

const sortedWeekdays = (values: PurchaseListFormValues): number[] => [...values.weekdays].sort((a, b) => a - b)
const sameDays = (a: number[], b: number[]): boolean => a.length === b.length && a.every((day, index) => day === b[index])
const itemIds = (values: PurchaseListFormValues): string[] => values.items.map((each) => each.item.id)
const sameItems = (a: PurchaseListFormValues, b: PurchaseListFormValues): boolean => {
  const left = itemIds(a)
  const right = itemIds(b)
  return left.length === right.length && left.every((id, index) => id === right[index])
}

export function toCreateListBody(values: PurchaseListFormValues): CreatePurchaseListBody {
  const description = values.description.trim()
  return {
    name: values.name.trim(),
    ...(description ? { description } : {}),
    frequency: values.frequency,
    ...(values.frequency === 'weekly' ? { weekdays: sortedWeekdays(values) } : {}),
    ...(values.frequency === 'monthly' && values.monthDay !== null ? { month_day: values.monthDay } : {}),
    // The server fills today (São Paulo) when it is not sent: only a date the person changed goes
    ...(values.startsOnChanged && values.startsOn !== null ? { starts_on: values.startsOn } : {}),
    item_ids: itemIds(values),
  }
}

/** Only what changed (D5); the calendar fields follow the rule of §6: the field the old frequency used goes `null`. */
export function toUpdateListBody(values: PurchaseListFormValues, baseline: PurchaseListFormValues, expectedUpdatedAt: string): UpdatePurchaseListBody {
  const body: UpdatePurchaseListBody = { expected_updated_at: expectedUpdatedAt }
  if (values.name.trim() !== baseline.name.trim()) body.name = values.name.trim()
  if (values.description.trim() !== baseline.description.trim()) body.description = values.description.trim() || null
  if (values.status !== baseline.status) body.status = values.status
  if (values.frequency !== baseline.frequency) {
    body.frequency = values.frequency
    if (values.frequency === 'weekly') body.weekdays = sortedWeekdays(values)
    else if (baseline.frequency === 'weekly') body.weekdays = null
    if (values.frequency === 'monthly') body.month_day = values.monthDay
    else if (baseline.frequency === 'monthly') body.month_day = null
  } else {
    if (values.frequency === 'weekly' && !sameDays(sortedWeekdays(values), sortedWeekdays(baseline))) body.weekdays = sortedWeekdays(values)
    if (values.frequency === 'monthly' && values.monthDay !== baseline.monthDay) body.month_day = values.monthDay
  }
  if (values.startsOn !== null && values.startsOn !== baseline.startsOn) body.starts_on = values.startsOn
  if (!sameItems(values, baseline)) body.item_ids = itemIds(values)
  return body
}

/** How many fields differ from the saved state; zero means nothing to save. */
export function countListChanges(values: PurchaseListFormValues, baseline: PurchaseListFormValues): number {
  const checks = [
    values.name.trim() !== baseline.name.trim(),
    values.description.trim() !== baseline.description.trim(),
    values.status !== baseline.status,
    values.frequency !== baseline.frequency,
    values.frequency === 'weekly' && !sameDays(sortedWeekdays(values), sortedWeekdays(baseline)),
    values.frequency === 'monthly' && values.monthDay !== baseline.monthDay,
    values.startsOn !== baseline.startsOn,
    !sameItems(values, baseline),
  ]
  return checks.filter(Boolean).length
}

const LIST_FIELD = { name: 'name', description: 'description', weekdays: 'weekdays', month_day: 'monthDay', starts_on: 'startsOn', item_ids: 'items' } as const

/** Turns an API error into what the form shows (§10); decided by the `code`, the item errors by the order that was sent (D6). */
export function toListErrors(error: ApiError, sentItemIds: string[]): PurchaseListFeedback {
  const feedback: PurchaseListFeedback = { alert: null, stale: false, notFound: false, limit: false, fields: {} }
  switch (error.code) {
    case 'PURCHASE_LIST_CHANGED':
      return { ...feedback, stale: true, alert: error.message }
    case 'PURCHASE_LIST_NOT_FOUND':
      return { ...feedback, notFound: true }
    case 'PURCHASE_LIST_LIMIT_REACHED':
      return { ...feedback, limit: true, alert: error.message }
    case 'PURCHASE_LIST_NAME_TAKEN':
      return { ...feedback, fields: { name: error.message } }
    case 'PURCHASE_LIST_STARTS_IN_PAST':
      return { ...feedback, fields: { startsOn: error.message } }
    case 'VALIDATION_ERROR':
    case 'ITEM_NOT_FOUND':
    case 'SEMI_PREPARED_PURCHASE_NOT_ALLOWED':
    case 'ITEM_INACTIVE': {
      let itemErrors = false
      for (const [path, message] of Object.entries(error.fields)) {
        const match = /^item_ids\.(\d+)$/.exec(path)
        if (match) {
          const id = sentItemIds[Number(match[1])]
          if (id && !feedback.fields[`items.${id}`]) {
            feedback.fields[`items.${id}`] = message
            itemErrors = true
          }
        } else if (path in LIST_FIELD) {
          const mapped = LIST_FIELD[path as keyof typeof LIST_FIELD]
          if (!feedback.fields[mapped]) feedback.fields[mapped] = message
        }
      }
      if (itemErrors) feedback.alert = PURCHASE_LIST_ITEMS_REVIEW_NOTICE
      else if (Object.keys(feedback.fields).length === 0) feedback.alert = error.message
      return feedback
    }
  }
  return { ...feedback, alert: error.message }
}

// ---- Price analysis (Purchasing 19 §8.3): the texts only pick among the parcels of the answer ----

const MINUS = '\u2212'
const ZERO = '0.00'

function magnitude(value: string): string {
  return value.startsWith('-') ? value.slice(1) : value
}

function negate(value: string): string {
  return value.startsWith('-') ? value.slice(1) : `-${value}`
}

/** "+R$ 19,70" | "−R$ 25,00" (U+2212) | "R$ 0,00". */
export function signedMoney(value: string): string {
  const order = compareDecimal(value, ZERO)
  if (order === 0) return formatMoney(ZERO)
  return `${order > 0 ? '+' : MINUS}${formatMoney(magnitude(value))}`
}

/** "+7,7%" | "−6,3%" | "0,0%"; null stays null. */
export function signedPercent(value: string | null): string | null {
  if (value === null) return null
  const order = compareDecimal(value, ZERO)
  const shown = `${formatDecimal(magnitude(value), { minPlaces: 1, maxPlaces: 1 })}%`
  if (order === 0) return shown
  return `${order > 0 ? '+' : MINUS}${shown}`
}

/** Paid more is red, paid less is green, equal or nothing is neutral (D4). */
export function impactTone(value: string | null): 'danger' | 'success' | 'neutral' {
  if (value === null) return 'neutral'
  const order = compareDecimal(value, ZERO)
  if (order > 0) return 'danger'
  return order < 0 ? 'success' : 'neutral'
}

/** "Pago R$ 255,70 · 108,3% do estimado"; null without an estimate. */
export function paidShareText(totals: Pick<PriceAnalysisTotals, 'estimated_total' | 'paid_total'>): string | null {
  const estimated = Number(totals.estimated_total)
  if (!(estimated > 0)) return null
  const share = ((Number(totals.paid_total) / estimated) * 100).toFixed(1)
  return `Pago ${formatMoney(totals.paid_total)} · ${formatDecimal(share, { minPlaces: 1, maxPlaces: 1 })}% do estimado`
}

/** "1 insumo" | "N insumos". */
export function analysisItemsNoun(count: number): string {
  return count === 1 ? '1 insumo' : `${count} insumos`
}

type EffectTotals = Pick<PriceAnalysisTotals, 'price_impact' | 'price_impact_percent'>

/** The effect of the price alone, for the purchase or for one Pedido (D2: no sums here). */
export function priceEffectText(totals: EffectTotals, comparedCount: number, scope: 'purchase' | 'order'): string {
  if (comparedCount === 0) {
    return scope === 'purchase' ? 'Nenhum insumo tinha preço de referência para comparar.' : 'Nenhum insumo comparado neste Pedido.'
  }
  const order = compareDecimal(totals.price_impact, ZERO)
  const tail =
    scope === 'order'
      ? ' neste Pedido'
      : comparedCount === 1
        ? ' no 1 insumo comparado.'
        : ` nos ${comparedCount} insumos comparados.`
  if (order === 0) return `Os preços ficaram iguais${tail}`
  const percent = signedPercent(totals.price_impact_percent)
  const amount = `${formatMoney(magnitude(totals.price_impact))}${percent ? ` (${percent})` : ''}`
  return `Os preços ${order > 0 ? 'subiram' : 'baixaram'} ${amount}${tail}`
}

function joinParts(parts: string[]): string {
  if (parts.length <= 1) return parts.join('')
  return `${parts.slice(0, -1).join(', ')}, e ${parts[parts.length - 1]}`
}

/** What is left of the difference once the price is taken out: items without reference, items that did not come, the quantity. */
export function restText(analysis: PriceAnalysis): string | null {
  const { totals } = analysis
  const restValue = addDecimal(totals.difference, negate(totals.price_impact), 2) // identity of Purchasing 13 §6.3
  if (compareDecimal(restValue, ZERO) === 0) return null
  const parts: string[] = []

  const noReference = analysis.items.filter((line) => line.status === 'received' && line.reference_price === null && line.paid_total !== null)
  if (noReference.length > 0 && compareDecimal(totals.without_reference_paid, ZERO) !== 0) {
    if (noReference.length <= ANALYSIS_NAMES_MAX) {
      for (const line of noReference) parts.push(`${signedMoney(line.paid_total as string)} de ${line.item.name}, que não tinha preço de referência`)
    } else {
      parts.push(`${signedMoney(totals.without_reference_paid)} de ${noReference.length} insumos sem preço de referência`)
    }
  }

  const notCame = analysis.items.filter((line) => line.status === 'cancelled' && line.estimated_total !== null)
  if (notCame.length > 0 && compareDecimal(totals.not_received_estimated, ZERO) !== 0) {
    if (notCame.length <= ANALYSIS_NAMES_MAX) {
      for (const line of notCame) parts.push(`${signedMoney(negate(magnitude(line.estimated_total as string)))} de ${line.item.name}, que não veio`)
    } else {
      parts.push(`${signedMoney(negate(magnitude(totals.not_received_estimated)))} de ${notCame.length} insumos que não vieram`)
    }
  }

  const quantityOrder = compareDecimal(totals.quantity_effect, ZERO)
  if (quantityOrder !== 0) {
    parts.push(`${signedMoney(totals.quantity_effect)} porque chegou ${quantityOrder > 0 ? 'mais' : 'menos'} do que o pedido`)
  }

  if (parts.length === 0) return null // a rest the lines cannot explain: say nothing instead of an empty sentence
  const shown = compareDecimal(restValue, ZERO) > 0 ? formatMoney(restValue) : signedMoney(restValue)
  return `O resto da diferença (${shown}) não é preço: ${joinParts(parts)}.`
}

/** The lines of a Pedido: received by position, then the ones that did not come (D8). */
export function analysisOrderLines(analysis: PriceAnalysis, order: PriceAnalysisOrder): PriceAnalysisLine[] {
  const key = order.supplier?.id ?? null
  const own = analysis.items.filter((line) => (line.supplier?.id ?? null) === key)
  const byPosition = (a: PriceAnalysisLine, b: PriceAnalysisLine) => a.position - b.position
  return [
    ...own.filter((line) => line.status === 'received').sort(byPosition),
    ...own.filter((line) => line.status === 'cancelled').sort(byPosition),
  ]
}

/** The received lines that had a reference price: the ones the price effect speaks about. */
export function comparedLinesCount(lines: PriceAnalysisLine[]): number {
  return lines.filter((line) => line.status === 'received' && line.reference_price !== null && line.price_impact !== null).length
}

type UnitKey = keyof typeof UNIT_LABELS

/** "9 kg". */
export function analysisQuantityText(quantity: string, unit: UnitKey): string {
  return `${formatDecimal(quantity)} ${UNIT_LABELS[unit]}`
}

/** "R$ 5,20/kg". */
export function unitMoneyText(value: string, unit: UnitKey): string {
  return `${formatMoney(value)}/${UNIT_LABELS[unit]}`
}

/** "+R$ 0,40/kg". */
export function signedUnitMoney(value: string, unit: UnitKey): string {
  return `${signedMoney(value)}/${UNIT_LABELS[unit]}`
}

/** 1 when more was paid than estimated, -1 when less, 0 when equal (the bar and the legend of the summary). */
export function compareTotals(totals: Pick<PriceAnalysisTotals, 'paid_total' | 'estimated_total'>): -1 | 0 | 1 {
  return compareDecimal(totals.paid_total, totals.estimated_total)
}

/** "SKU H-008", or null: the item reference of the analysis carries no category (Purchasing 19 §3, revision 1). */
export function analysisItemMeta(item: { sku: string | null }): string | null {
  return item.sku ? `SKU ${item.sku}` : null
}
