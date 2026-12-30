// Plain texts of the recipe history (Tech-spec 38 §6.3). Pure functions, as utils.ts: the
// component only lays them out.
import type { z } from 'zod'

import { formatDecimal, formatMoney } from '@/shared/utils/decimal'

import { UNIT_LABELS } from './constants'
import { historyChangeSchema, historyItemsSchema, historyShelfLivesSchema } from './schemas/recipe-history.schema'
import type { RecipeHistoryEntry, Unit } from './types'
import { prepTimeText } from './utils'

export interface RecipeHistoryText {
  title: string
  details: string[]
}

type Changes = NonNullable<RecipeHistoryEntry['changes']>
type Line = z.infer<typeof historyItemsSchema>['added'][number]

const TITLES: Record<string, string> = {
  create: 'Ficha cadastrada',
  update: 'Ficha alterada',
  deactivate: 'Ficha inativada',
  reactivate: 'Ficha reativada',
  single_dish: 'Dividida para 1 prato',
  unit_change: 'Unidade de um insumo trocada',
}

const DECIMAL = /^-?\d+(\.\d+)?$/
/** A text of a value; null when it has another shape, and the line is left out. */
type Format = (value: unknown) => string | null
const orDash =
  (format: Format): Format =>
  (value) =>
    value === null || value === undefined || value === '' ? '—' : format(value)

const text = orDash((value) => (typeof value === 'string' ? value : null))
const integer = orDash((value) => (typeof value === 'number' ? String(value) : null))
const minutes = orDash((value) => (typeof value === 'number' ? prepTimeText(value) : null))
const decimal = orDash((value) => (typeof value === 'string' && DECIMAL.test(value) ? formatDecimal(value) : null))
const money = orDash((value) => (typeof value === 'string' && DECIMAL.test(value) ? formatMoney(value) : null))

/** In the order of the page: name and data, then the values. */
const FIELDS: [field: string, label: string, format: Format][] = [
  ['name', 'Nome', text],
  ['category', 'Categoria', text],
  ['serving_container', 'Recipiente de serviço', text],
  ['portions', 'Porções', integer],
  ['prep_time_minutes', 'Tempo de preparo', minutes],
  ['labor_cost', 'Mão de obra', money],
  ['additional_costs', 'Gastos adicionais', money],
  ['losses_cost', 'Perdas', money],
  ['other_fees', 'Outros valores', money],
  ['markup', 'Markup', decimal],
  ['menu_price', 'Preço de venda', money],
]

function fieldLine(changes: Changes, field: string, label: string, format: Format): string[] {
  const change = historyChangeSchema.safeParse(changes[field])
  if (!(field in changes) || !change.success) return []
  const from = format(change.data.from)
  const to = format(change.data.to)
  return from === null || to === null ? [] : [`${label}: ${from} → ${to}`]
}

const unitText = (unit: unknown): string => UNIT_LABELS[unit as Unit] ?? String(unit)
const quantity = (value: string, unit: unknown): string => `${formatDecimal(value)} ${unitText(unit)}`

/** The unit only changes with the quantity (a dish split into one): one line for both. */
function yieldLine(changes: Changes, yieldUnit: Unit): string[] {
  const unit = historyChangeSchema.safeParse(changes.yield_unit)
  const [from, to] = 'yield_unit' in changes && unit.success ? [unit.data.from, unit.data.to] : [yieldUnit, yieldUnit]
  const withUnit = (value: unknown, of: unknown) => {
    const number = decimal(value)
    return number === null || number === '—' ? number : `${number} ${unitText(of)}`
  }
  const change = historyChangeSchema.safeParse(changes.yield_quantity)
  if (!('yield_quantity' in changes) || !change.success) return []
  const before = withUnit(change.data.from, from)
  const after = withUnit(change.data.to, to)
  return before === null || after === null ? [] : [`Rendimento: ${before} → ${after}`]
}

function changedLine(from: Line, to: Line): string {
  const name = from.name === to.name ? to.name : `${from.name} → ${to.name}`
  const sameUnit = from.unit === to.unit
  const gross = `${quantity(from.gross, from.unit)} → ${quantity(to.gross, to.unit)}`
  const net = `${quantity(from.net, from.unit)} → ${quantity(to.net, to.unit)}`
  if (sameUnit && from.gross === to.gross) return `${name}, líquida: ${net}`
  return sameUnit && from.net === to.net ? `${name}: ${gross}` : `${name}: ${gross} (líquida: ${net})`
}

function itemLines(changes: Changes): string[] {
  const items = historyItemsSchema.safeParse(changes.items)
  if (!items.success) return []
  return [
    ...items.data.added.map((line) => `Incluiu ${line.name} (${quantity(line.gross, line.unit)})`),
    ...items.data.removed.map((line) => `Tirou ${line.name} (${quantity(line.gross, line.unit)})`),
    ...items.data.changed.map(({ from, to }) => changedLine(from, to)),
  ]
}

function shelfLifeLine(changes: Changes): string[] {
  const lives = historyShelfLivesSchema.safeParse(changes.shelf_lives)
  if (!lives.success) return []
  const list = (modes: typeof lives.data.from) => modes?.map((mode) => `${mode.name} ${mode.hours} h`).join(', ') || '—'
  return [`Validade: ${list(lives.data.from)} → ${list(lives.data.to)}`]
}

/** A field the screen does not know, or in another shape, is left out. */
export function describeRecipeHistory(entry: RecipeHistoryEntry, yieldUnit: Unit): RecipeHistoryText {
  const { changes } = entry
  // Dividing always changes the quantities; "Já são de 1 prato" never does
  const corrected = entry.action === 'single_dish' && !(changes && 'items' in changes)
  const title = corrected ? 'Corrigida para 1 prato' : (TITLES[entry.action] ?? TITLES.update!)
  if (!changes) return { title, details: [] }
  return {
    title,
    details: [
      ...FIELDS.flatMap(([field, label, format]) => fieldLine(changes, field, label, format)),
      ...('description' in changes ? ['Descrição alterada'] : []),
      ...yieldLine(changes, yieldUnit),
      ...itemLines(changes),
      ...('steps' in changes ? ['Modo de preparo alterado'] : []),
      ...shelfLifeLine(changes),
    ],
  }
}
