import type { z } from 'zod'

import type {
  categoryOptionSchema,
  itemOptionSchema,
  movementItemSchema,
  movementLotSchema,
  movementOriginSchema,
  movementPackageSchema,
  movementSchema,
  movementsSummarySchema,
  movementTypeSchema,
  unitSchema,
} from './schemas/movement.schema'

export type MovementType = z.infer<typeof movementTypeSchema>
export type Movement = z.infer<typeof movementSchema>
export type MovementsSummary = z.infer<typeof movementsSummarySchema>
export type CategoryOption = z.infer<typeof categoryOptionSchema>
export type Unit = z.infer<typeof unitSchema>
export type ItemOption = z.infer<typeof itemOptionSchema>
export type MovementItem = z.infer<typeof movementItemSchema>
export type MovementPackage = z.infer<typeof movementPackageSchema>
/** Unit the API records quantities in: "g", "ml" or "un". */
export type BaseUnit = MovementItem['base_unit']

/** "tipo" of the URL, in Portuguese (Transactions 05 §7.2). */
export type MovementTypeFilter =
  | 'entrada'
  | 'entrada-producao'
  | 'saida'
  | 'perda'
  | 'ajuste'
  | 'estorno'
  | 'saldo-inicial'
  | 'consumo-venda'
/** Who wrote a line through the contract: production (Transactions 11) or sales (Transactions 17). */
export type MovementOrigin = z.infer<typeof movementOriginSchema>
export type PeriodPreset = 'hoje' | '7-dias' | 'mes' | 'personalizado'

/** Filters of the page as kept in the URL. from/to only with "personalizado" (YYYY-MM-DD). */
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
  origin: MovementOrigin | null
  categoryId: string | null
  period: Period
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

/** Body of POST /inventory/movements (Transactions 02 §4.1). */
export type CreateMovementPayload =
  | {
      movement_type: 'purchase'
      item_id: string
      quantity: string
      cost: { unit_price: string } | { total_value: string }
      reason?: string
      notes?: string
    } & ({ unit: Unit } | { package_id: string })
  | {
      movement_type: 'production_use' | 'waste'
      lot_id?: string
      item_id: string
      quantity: string
      unit: Unit
      reason: string
      notes?: string
    }
  | {
      movement_type: 'stock_adjustment'
      lot_id?: string
      item_id: string
      quantity: string
      unit: Unit
      direction: 'increase' | 'decrease'
      unit_price?: string
      reason: string
      notes?: string
    }

/** A lot of a semi-prepared item, for the Saída with lot (Transactions 14). */
export type MovementLot = z.infer<typeof movementLotSchema>

/** A shortcut of the URL that opens "Nova Movimentação" filled (Transactions 14 and 19). */
export type MovementPreset =
  // ?novo=saida&insumo&lote: the lot page (Transactions 14)
  | { kind: 'exit'; itemId: string; lotId: string | null }
  // ?novo=ajuste&insumo&sentido&quantidade&motivo: "Ajustar estoque" of a stock count (Transactions 19);
  // the quantity is in the display unit of the item
  | { kind: 'adjustment'; itemId: string; direction: 'increase' | 'decrease'; quantity: string; reason: string }
