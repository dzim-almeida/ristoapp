// Plain texts of the item history (Inventory 08 §9.6). Pure functions, as utils.ts: the
// component only lays them out.
import { formatDecimal } from '@/shared/utils/decimal'

import { UNIT_LABELS } from './constants'
import type { BaseUnit, HistoryContext, HistoryEntry, Unit } from './types'

export interface HistoryText {
  title: string
  details: string[]
}

type Change = { from?: unknown; to?: unknown }
type Changes = Record<string, Change>

const ITEM_TITLES: Record<HistoryEntry['action'], string> = {
  create: 'Insumo cadastrado',
  update: 'Insumo alterado',
  deactivate: 'Insumo inativado',
  reactivate: 'Insumo reativado',
  delete: 'Insumo excluído',
}

const PACKAGE_VERBS: Record<HistoryEntry['action'], string> = {
  create: 'cadastrado',
  update: 'alterado',
  deactivate: 'inativado',
  reactivate: 'reativado',
  delete: 'excluído',
}

/** Field order of the detail lines; unknown fields come after them. */
const FIELD_ORDER = [
  'name',
  'sku',
  'description',
  'group_id',
  'category_id',
  'unit',
  'base_unit',
  'min_stock',
  'max_stock',
  'correction_factor',
  'is_resale',
  'valuation_method',
  'factor',
  'is_active',
  'replaced_by_id',
]

const text = (value: unknown): string => (value === null || value === undefined || value === '' ? '—' : String(value))
const quantity = (value: unknown, base: BaseUnit): string =>
  typeof value === 'string' ? `${formatDecimal(value)} ${base}` : text(value)
const factor = (value: unknown): string =>
  typeof value === 'string' ? formatDecimal(value, { minPlaces: 2, maxPlaces: 2 }) : text(value)
const yesNo = (value: unknown): string => (value === true ? 'Sim' : value === false ? 'Não' : '—')
const unitLabel = (value: unknown): string => UNIT_LABELS[value as Unit] ?? text(value)
// Old audit entries only: the valuation rule was removed (ADR-001), the log keeps its changes
const LEGACY_VALUATION_LABELS: Record<string, string> = {
  moving_average: 'Custo médio',
  last_purchase: 'Última compra',
}
const valuationLabel = (value: unknown): string => LEGACY_VALUATION_LABELS[String(value)] ?? text(value)

function line(field: string, change: Change, changes: Changes, context: HistoryContext): string {
  // Quantities in the base unit of their time: the entry's own, when it changed the base
  const baseChange = changes.base_unit
  const fromBase = (baseChange?.from as BaseUnit | undefined) ?? context.baseUnit
  const toBase = (baseChange?.to as BaseUnit | undefined) ?? context.baseUnit
  switch (field) {
    case 'name':
      return `Nome: ${text(change.from)} → ${text(change.to)}`
    case 'sku':
      return `SKU: ${text(change.from)} → ${text(change.to)}`
    case 'description':
      return 'Descrição alterada'
    case 'group_id': {
      const from = typeof change.from === 'string' ? context.groupName(change.from) : null
      const to = typeof change.to === 'string' ? context.groupName(change.to) : null
      return from && to ? `Grupo: ${from} → ${to}` : 'Grupo alterado'
    }
    case 'category_id': {
      // null is "no category": the category is optional (Inventory 47)
      const name = (value: unknown): string | null =>
        value === null ? 'sem categoria' : typeof value === 'string' ? context.categoryName(value) : null
      const from = name(change.from)
      const to = name(change.to)
      return from && to ? `Categoria: ${from} → ${to}` : 'Categoria alterada'
    }
    case 'unit':
      return `Unidade de medida: ${unitLabel(change.from)} → ${unitLabel(change.to)}`
    case 'base_unit':
      return `Unidade base: ${text(change.from)} → ${text(change.to)}`
    case 'min_stock':
      return `Estoque mínimo: ${quantity(change.from, fromBase)} → ${quantity(change.to, toBase)}`
    case 'max_stock':
      return `Estoque máximo: ${quantity(change.from, fromBase)} → ${quantity(change.to, toBase)}`
    case 'correction_factor':
      return `Fator de correção alterado de ${factor(change.from)} para ${factor(change.to)}`
    case 'is_resale':
      return `Item de revenda: ${yesNo(change.from)} → ${yesNo(change.to)}`
    case 'valuation_method':
      return `Regra de valoração: ${valuationLabel(change.from)} → ${valuationLabel(change.to)}`
    case 'factor':
      return `Fator: ${quantity(change.from, context.baseUnit)} → ${quantity(change.to, context.baseUnit)}`
    case 'is_active':
      return `Situação: ${change.from === true ? 'Ativo' : 'Inativo'} → ${change.to === true ? 'Ativo' : 'Inativo'}`
    case 'replaced_by_id':
      return 'Substituído por um insumo na unidade nova'
    default:
      // A field the backend added and the screen does not know yet
      return `${field} alterado`
  }
}

function updateLines(changes: Changes | null, context: HistoryContext): string[] {
  if (!changes) return []
  const fields = Object.keys(changes)
  const known = FIELD_ORDER.filter((field) => field in changes)
  const unknown = fields.filter((field) => !FIELD_ORDER.includes(field))
  return [...known, ...unknown].map((field) => line(field, changes[field]!, changes, context))
}

/** Title and detail lines of a history entry. */
export function describeHistoryEntry(entry: HistoryEntry, context: HistoryContext): HistoryText {
  const changes = entry.changes as Changes | null
  if (entry.entity_type === 'package') {
    const title = `Fardo ${entry.entity_name} ${PACKAGE_VERBS[entry.action]}`
    if (entry.action === 'create') {
      const factor = changes?.factor?.to
      return { title, details: factor === undefined ? [] : [`Contém ${quantity(factor, context.baseUnit)}`] }
    }
    return { title, details: entry.action === 'update' ? updateLines(changes, context) : [] }
  }
  return { title: ITEM_TITLES[entry.action], details: entry.action === 'update' ? updateLines(changes, context) : [] }
}

/**
 * Base unit of each entry at its time (found in the end-to-end check): an entry older than a
 * base change used the base before it. Entries of the change's own transaction share its
 * timestamp and are already in the new base. Only the page on screen is known, so a change
 * on an earlier page does not reach the entries of the next ones.
 */
export function historyBaseUnits(entries: HistoryEntry[], currentBase: BaseUnit): Map<string, BaseUnit> {
  const changes = entries
    .filter((entry) => entry.entity_type === 'item' && entry.changes?.base_unit)
    .map((entry) => ({ at: Date.parse(entry.created_at), from: (entry.changes!.base_unit as Change).from as BaseUnit }))
    .sort((a, b) => b.at - a.at)
  const bases = new Map<string, BaseUnit>()
  for (const entry of entries) {
    const at = Date.parse(entry.created_at)
    let base = currentBase
    for (const change of changes) if (change.at > at) base = change.from
    bases.set(entry.id, base)
  }
  return bases
}
