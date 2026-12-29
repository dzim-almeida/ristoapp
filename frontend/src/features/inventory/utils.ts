import { formatDecimal, multiplyDecimal } from '@/shared/utils/decimal'

import {
  COUNTED_AGO_DANGER_DAYS,
  COUNTED_AGO_WARNING_DAYS,
  PRICE_SOURCE_FALLBACK,
  PRICE_SOURCE_LABELS,
  SUPPLIERS_PER_ITEM_MAX,
  UNIT_LABELS,
  UNIT_TO_BASE,
} from './constants'
import type { BaseUnit, ItemSupplier, SupplierPriceSource, Unit } from './types'

/** "45.500" + kg → "45,5 kg" (no trailing zeros). */
export function formatQuantity(value: string, unit: Unit): string {
  return `${formatDecimal(value)} ${UNIT_LABELS[unit]}`
}

/** Units too small to read a price in: the cost shows per the larger one (production review R3). */
const COST_UNIT: Partial<Record<Unit, Unit>> = { g: 'kg', ml: 'l' }

/**
 * A unit cost as the screens show it: 2 places, and per kg or L when the item is kept in g or ml
 * ("0.0108" per g → R$ 10,80 per kg). Display only: the stored cost keeps its 4 places.
 */
export function displayUnitCost(value: string, unit: Unit): { amount: string; unit: string } {
  const larger = COST_UNIT[unit]
  const cost = larger ? multiplyDecimal(value, '1000', 4) : value
  return { amount: `R$ ${formatDecimal(cost, { minPlaces: 2, maxPlaces: 2 })}`, unit: UNIT_LABELS[larger ?? unit] }
}

/** Cost per display unit: "10.7500" + kg → "R$ 10,75 / kg"; "0.0108" + g → "R$ 10,80 / kg". null → null. */
export function formatUnitCost(value: string | null, unit: Unit): string | null {
  if (value === null) return null
  const cost = displayUnitCost(value, unit)
  return `${cost.amount} / ${cost.unit}`
}

/** The unit a cost is read per: kg for an item kept in g, L for ml, the unit itself otherwise. */
export function costUnit(unit: Unit): Unit {
  return COST_UNIT[unit] ?? unit
}

/** A cost per `from` brought to `to`, of the same quantity: "50" per kg → "0.0500000" per g. Exact up to 7 places. */
export function convertUnitCost(value: string, from: Unit, to: Unit): string {
  const source = UNIT_TO_BASE[from].factor
  const target = UNIT_TO_BASE[to].factor
  const ratio = source === target ? '1' : target === '1000' ? '1000' : '0.001'
  return multiplyDecimal(value, ratio, 7)
}

/** "insumo" or "insumos" in the range of the table footer ("Exibindo 1 a 10 de 124 insumos"). */
export function itemsNoun(count: number): string {
  return count === 1 ? 'insumo' : 'insumos'
}

const DATE = new Intl.DateTimeFormat('pt-BR', { day: '2-digit', month: '2-digit', year: 'numeric' })

/** "2026-10-07T13:00:00Z" → "07/10/2026", in the browser's time zone. */
export function formatDate(iso: string): string {
  return DATE.format(new Date(iso))
}

/** "categoria" or "categorias" in the range of the table footer. */
export function categoriesNoun(count: number): string {
  return count === 1 ? 'categoria' : 'categorias'
}

/** "grupo" or "grupos" in the range of the table footer. */
export function groupsNoun(count: number): string {
  return count === 1 ? 'grupo' : 'grupos'
}

export type GroupNoticeKind = 'created' | 'renamed' | 'deleted'

/** Notice after a group write (Inventory 48 §9.5). */
export function groupNotice(kind: GroupNoticeKind, name: string): string {
  const verb = { created: 'criado', renamed: 'renomeado', deleted: 'excluído' }[kind]
  return `${name} foi ${verb}.`
}

/** Notice after the admin marks or unmarks a group in the CMV (Inventory 51 §8.2). */
export function groupCmvNotice(countsInCmv: boolean, name: string): string {
  return countsInCmv ? `${name} agora conta no CMV.` : `${name} saiu do CMV.`
}

export type CategoryNoticeKind = 'created' | 'linked' | 'renamed' | 'deactivated' | 'reactivated' | 'unlinked'

/** Notice after a category write on the group detail (Inventory 48 §9.5). */
export function categoryNotice(kind: CategoryNoticeKind, name: string): string {
  const text = {
    created: 'foi criada e adicionada ao grupo.',
    linked: 'foi vinculada ao grupo.',
    renamed: 'foi renomeada.',
    deactivated: 'foi inativada.',
    reactivated: 'foi reativada.',
    unlinked: 'foi desvinculada do grupo.',
  }[kind]
  return `${name} ${text}`
}

/** Same rule as the backend normalize_name: no accents, case-folded, collapsed spaces. */
export function normalizeName(value: string): string {
  return value
    .replace(/\s+/g, ' ')
    .trim()
    .normalize('NFKD')
    .replace(/[\u0300-\u036f]/g, '')
    .toLowerCase()
}

/** "10" × "1200" in the base unit: "12.000 g". Rounded half up to 4 places, as the API. */
export function basePreview(quantity: string, factorBase: string, base: BaseUnit): string {
  return `${formatDecimal(multiplyDecimal(quantity, factorBase, 4))} ${base}`
}

const DATE_TIME = new Intl.DateTimeFormat('pt-BR', {
  day: '2-digit',
  month: '2-digit',
  year: 'numeric',
  hour: '2-digit',
  minute: '2-digit',
})

/** "2026-10-08T17:00:37Z" → "08/10/2026, 14:00" → "08/10/2026 14:00", in the browser's time zone. */
export function formatDateTime(iso: string): string {
  return DATE_TIME.format(new Date(iso)).replace(',', '')
}

/**
 * A quantity of one unit in another of the same quantity, as the edition shows it after
 * kg ↔ g (Inventory 08 D8): "5" kg → "5000.000" g; 3 places, rounded half up as the API.
 */
export function convertDisplayQuantity(value: string, from: Unit, to: Unit): string {
  const source = UNIT_TO_BASE[from].factor
  const target = UNIT_TO_BASE[to].factor
  const ratio = source === target ? '1' : source === '1000' ? '1000' : '0.001'
  return multiplyDecimal(value, ratio, 3)
}

export type CountedAgoTone = 'muted' | 'warning' | 'danger'

/** Calendar days between the local date of `iso` and the one of `now`. */
export function localDaysSince(iso: string, now: Date = new Date()): number {
  const at = new Date(iso)
  const from = Date.UTC(at.getFullYear(), at.getMonth(), at.getDate())
  const to = Date.UTC(now.getFullYear(), now.getMonth(), now.getDate())
  return Math.round((to - from) / 86_400_000)
}

/** The tone of a count of `days` ago (count decision 55, provisional: P23). */
export function countedAgoTone(days: number): CountedAgoTone {
  if (days > COUNTED_AGO_DANGER_DAYS) return 'danger'
  return days > COUNTED_AGO_WARNING_DAYS ? 'warning' : 'muted'
}

/** "contado há 9 dias" under a balance (Inventory 32 §12.8), in the browser's time zone. */
export function countedAgo(iso: string | null, now: Date = new Date()): { text: string; tone: CountedAgoTone } {
  if (iso === null) return { text: 'ainda não contado', tone: 'muted' }
  const days = Math.max(0, localDaysSince(iso, now))
  if (days === 0) return { text: 'contado hoje', tone: 'muted' }
  if (days === 1) return { text: 'contado ontem', tone: 'muted' }
  return { text: `contado há ${days} dias`, tone: countedAgoTone(days) }
}

/** The category of an item as the list and the header show it: optional since Inventory 47. */
export function categoryLabel(category: { name: string; is_active: boolean } | null): string {
  if (category === null) return 'Sem categoria'
  return category.is_active ? category.name : `${category.name} (inativa)`
}

/** The group filter's trigger: "Todos os grupos", the group's name or "N grupos" (Inventory 49 §6.3). */
export function groupsLabel(ids: readonly string[], options: readonly { id: string; name: string }[]): string {
  if (ids.length === 0) return 'Todos os grupos'
  if (ids.length === 1) return options.find((option) => option.id === ids[0])?.name ?? '1 grupo'
  return `${ids.length} grupos`
}

// --- suppliers of the item (Inventory 56 §8.3) ----------------------------------------------------

/** "R$ 24,50 / kg"; "Sem preço" without one. */
export function formatSupplierPrice(price: string | null, unit: Unit): string {
  if (price === null) return 'Sem preço'
  return `R$ ${formatDecimal(price, { minPlaces: 2, maxPlaces: 4 })} / ${UNIT_LABELS[unit]}`
}

/** Date and origin of the last price change; null without a price or a date. */
export function priceUpdateText(row: Pick<ItemSupplier, 'price' | 'price_updated_at' | 'price_source'>): { date: string; source: string } | null {
  if (row.price === null || !row.price_updated_at || !row.price_source) return null
  const source = PRICE_SOURCE_LABELS[row.price_source as SupplierPriceSource] ?? PRICE_SOURCE_FALLBACK
  return { date: formatDate(row.price_updated_at), source }
}

/** "1 de 20 fornecedores", "3 de 20 fornecedores". */
export function supplierCountText(count: number): string {
  return `${count} de ${SUPPLIERS_PER_ITEM_MAX} fornecedores`
}
