import type { z } from 'zod'

import type {
  declaredLossSchema,
  lossCauseSchema,
  lossesSummarySchema,
  lossItemOptionSchema,
  lossSituationSchema,
  savedLossSchema,
} from './schemas/declared-loss.schema'

import type {
  categoryOptionSchema,
  itemKindSchema,
  itemOptionSchema,
  movementItemSchema,
  movementOriginSchema,
  movementPackageSchema,
  movementSchema,
  movementsSummarySchema,
  movementTypeSchema,
  unitSchema,
} from './schemas/movement.schema'
import type { myMovementKindSchema, myMovementSchema } from './schemas/my-movement.schema'

export type MovementType = z.infer<typeof movementTypeSchema>
/** Raw or semi-prepared (Inventory 36). */
export type ItemKind = z.infer<typeof itemKindSchema>
export type Movement = z.infer<typeof movementSchema>
export type MovementsSummary = z.infer<typeof movementsSummarySchema>
export type CategoryOption = z.infer<typeof categoryOptionSchema>
export type Unit = z.infer<typeof unitSchema>
export type ItemOption = z.infer<typeof itemOptionSchema>
export type MovementItem = z.infer<typeof movementItemSchema>
export type MovementPackage = z.infer<typeof movementPackageSchema>
/** Unit the API records quantities in: "g", "ml" or "un". */
export type BaseUnit = MovementItem['base_unit']

/** "tipo" of the URL, in Portuguese (Transactions 20 §6.2): the types an operation writes today. */
export type MovementTypeFilter =
  | 'entrada'
  | 'consumo-contagem'
  | 'saida-sem-leitura'
  | 'sobra-contagem'
  | 'leitura-etiqueta'
  | 'devolucao-etiqueta'
  | 'consumo-producao'
  | 'entrada-producao'
  | 'descarte'
  | 'estorno'
/** Who wrote a line through a contract: production (Transactions 11), sales (Transactions 17) or a stock count. */
export type MovementOrigin = z.infer<typeof movementOriginSchema>
/** "painel": the exact instants a dashboard shortcut sends (Transactions 21); never chosen by hand. */
export type PeriodPreset = 'hoje' | '7-dias' | 'mes' | 'personalizado' | 'painel'

/**
 * Filters of the page as kept in the URL. from/to only with "personalizado" (YYYY-MM-DD) or
 * "painel" (ISO 8601 instants with a time zone, Transactions 21).
 */
export interface MovementsFilters {
  search: string
  type: MovementTypeFilter | null
  origin: MovementOrigin | null
  categoryId: string | null
  period: PeriodPreset
  from: string | null
  to: string | null
  page: number
}

/** Instants of a period in ISO 8601: from inclusive, to exclusive (Transactions 03 D1). */
export interface Period {
  createdFrom: string
  createdTo: string
}

/** What the list asks the API: the filters with the period already in instants. */
export interface MovementsQuery {
  search: string
  type: MovementType | null
  /** "Saída sem leitura" and "Consumo da contagem" share a type (Inventory 36). */
  itemKind: ItemKind | null
  origin: MovementOrigin | null
  categoryId: string | null
  period: Period
  /** With a type: the reversals of lines of that type too (the dashboard shortcut, Transactions 21 D5). */
  includeReversals?: boolean
  page: number
}

export interface PaginationMeta {
  page: number
  page_size: number
  total_items: number
  total_pages: number
}

export interface Paginated<T> {
  data: T[]
  meta: PaginationMeta
}

/** Body of POST /inventory/movements: only the Entrada (Inventory 29, Transactions 20). */
export type CreateMovementPayload = {
  movement_type: 'purchase'
  item_id: string
  quantity: string
  cost: { unit_price: string } | { total_value: string }
  reason?: string
  notes?: string
  /** When it arrived, with a time zone; not in the future (count decision 130). */
  received_at: string
} & ({ unit: Unit } | { package_id: string })

/** A lot of a semi-prepared item, for the Saída with lot (Transactions 14). */


// --- declared losses (Transactions 20) ---------------------------------------------------------

export type LossCause = z.infer<typeof lossCauseSchema>
export type LossSituation = z.infer<typeof lossSituationSchema>
export type DeclaredLoss = z.infer<typeof declaredLossSchema>
export type LossesSummary = z.infer<typeof lossesSummarySchema>
export type SavedLoss = z.infer<typeof savedLossSchema>
export type LossItemOption = z.infer<typeof lossItemOptionSchema>

/** "Este mês" first, as H01; "tudo" has no period. */
export type LossPeriod = 'mes' | '7-dias' | 'hoje' | 'tudo' | 'painel'

/** Filters of the losses tab as kept in the URL (their own keys: the tabs keep theirs). */
export interface LossesFilters {
  search: string
  actorId: string | null
  cause: LossCause | null
  period: LossPeriod
  /** Instants of the dashboard period (ISO 8601), only with "painel" (Transactions 21). */
  from: string | null
  to: string | null
  page: number
}

/** What the list asks the API: occurred_from inclusive, occurred_to exclusive. */
export interface LossesQuery {
  search: string
  actorId: string | null
  cause: LossCause | null
  occurredFrom: string | null
  occurredTo: string | null
  page: number
}

/** Body of POST /inventory/declared-losses (Inventory 29 §5). */
export interface DeclareLossPayload {
  item_id: string
  quantity: string
  unit: Unit
  cause: LossCause
  occurred_at: string
}

/** Body of PATCH /inventory/declared-losses/{id}: the item never changes. */
export type UpdateLossPayload = Omit<DeclareLossPayload, 'item_id'>

/** A line of "Minhas movimentações" (Inventory 34). */
export type MyMovement = z.infer<typeof myMovementSchema>
export type MyMovementKind = z.infer<typeof myMovementKindSchema>
