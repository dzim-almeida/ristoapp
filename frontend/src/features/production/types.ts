import type { z } from 'zod'

import type {
  cancelKindSchema,
  categoryOptionSchema,
  closedOrderSchema,
  controlUnitSchema,
  labelUseSchema,
  lossCategorySchema,
  lossCauseSchema,
  consumedLotSchema,
  orderItemSchema,
  orderLotSchema,
  orderShelfLifeSchema,
  orderSchema,
  orderListItemSchema,
  ordersSummarySchema,
  orderStatusSchema,
  unitSchema,
} from './schemas/order.schema'
import type {
  chosenRecipeSchema,
  createdOrderSchema,
  orderPreviewSchema,
  previewItemSchema,
  previewOrderSchema,
  subRecipeOptionSchema,
} from './schemas/new-order.schema'
import type { expiryAlertSchema } from './schemas/expiry-alert.schema'
import type { operatorSchema } from './schemas/operator.schema'

import type {
  anyLotListItemSchema,
  anyLotSchema,
  itemCategoryOptionSchema,
  lotCookListItemSchema,
  lotCookSchema,
  lotInputSchema,
  lotLabelSchema,
  lotLabelsSchema,
  lotListItemSchema,
  lotMovementSchema,
  lotPortionSchema,
  lotRefSchema,
  lotSchema,
  lotsSummarySchema,
  lotStatusSchema,
  portionStatusSchema,
} from './schemas/lot.schema'

export type OrderStatus = z.infer<typeof orderStatusSchema>
export type CancelKind = z.infer<typeof cancelKindSchema>
export type ControlUnit = z.infer<typeof controlUnitSchema>
export type Unit = z.infer<typeof unitSchema>
export type OrderListItem = z.infer<typeof orderListItemSchema>
export type OrdersSummary = z.infer<typeof ordersSummarySchema>

/** "todos" is the default: pending orders of any day stay on the list. */
export type PeriodPreset = 'todos' | 'hoje' | '7-dias' | 'mes' | 'personalizado'

/** Filters of the page as kept in the URL. from/to only with "personalizado" (YYYY-MM-DD). */
export interface OrdersFilters {
  search: string
  status: OrderStatus | null
  categoryId: string | null
  period: PeriodPreset
  from: string | null
  to: string | null
  page: number
}

/** Instants of the opening period in ISO 8601: from inclusive, to exclusive. */
export interface Period {
  createdFrom: string
  createdTo: string
}

/** What the list asks the API: the filters with the period already in instants (null: all). */
export interface OrdersQuery {
  search: string
  status: OrderStatus | null
  categoryId: string | null
  period: Period | null
  page: number
}

export type CategoryOption = z.infer<typeof categoryOptionSchema>

export interface Paginated<T> {
  data: T[]
  meta: { page: number; page_size: number; total_items: number; total_pages: number }
}

/** Start (inclusive) and end (exclusive) of a day in the browser's time zone, as ISO UTC. */
export interface DayPeriod {
  dayFrom: string
  dayTo: string
}

// --- Nova Produção (Production 05) -----------------------------------------------------------

export type SubRecipeOption = z.infer<typeof subRecipeOptionSchema>
export type ChosenRecipe = z.infer<typeof chosenRecipeSchema>
export type PreviewItem = z.infer<typeof previewItemSchema>
export type PreviewOrder = z.infer<typeof previewOrderSchema>
export type OrderPreview = z.infer<typeof orderPreviewSchema>
export type CreatedOrder = z.infer<typeof createdOrderSchema>

/** A line of the selection as the API takes it. */
export interface OrderLinePayload {
  recipe_id: string
  quantity: string
}

/** A card of the selection: the chosen recipe, its volume and the error the API gave it. */
export interface SelectionLine {
  recipe: ChosenRecipe
  quantity: string | null
  /** RECIPE_INACTIVE and the like: the card must be removed (Production 05 §10). */
  recipeError: string | null
  /** A volume refused by the API. */
  quantityError: string | null
}

// --- detail and closing (Production 06) -------------------------------------------------------

export type LossCategory = z.infer<typeof lossCategorySchema>
/** The five causes the cancellation form offers (Production 20). */
export type LossCause = z.infer<typeof lossCauseSchema>
export type LabelUse = z.infer<typeof labelUseSchema>
export type OrderItem = z.infer<typeof orderItemSchema>
export type Order = z.infer<typeof orderSchema>
export type ClosedOrder = z.infer<typeof closedOrderSchema>

/** Body of POST /orders/{id}/cancellation (Production 02 §5). */
export type CancellationPayload =
  | { kind: 'unused'; justification: string }
  | { kind: 'loss'; category: LossCause; justification: string }

// --- lots (Production 08) ----------------------------------------------------------------------

export type LotStatus = z.infer<typeof lotStatusSchema>
export type PortionStatus = z.infer<typeof portionStatusSchema>
export type LotListItem = z.infer<typeof lotListItemSchema>
export type Lot = z.infer<typeof lotSchema>
/** The cook's and the device's lot: portions, never the kg left (Inventory 31). */
export type LotCookListItem = z.infer<typeof lotCookListItemSchema>
export type LotCook = z.infer<typeof lotCookSchema>
export type AnyLotListItem = z.infer<typeof anyLotListItemSchema>
export type AnyLot = z.infer<typeof anyLotSchema>
export type LotRef = z.infer<typeof lotRefSchema>
export type LotPortion = z.infer<typeof lotPortionSchema>
export type LotsSummary = z.infer<typeof lotsSummarySchema>
export type LotLabels = z.infer<typeof lotLabelsSchema>
export type LotLabel = z.infer<typeof lotLabelSchema>
export type LotMovement = z.infer<typeof lotMovementSchema>
export type LotInput = z.infer<typeof lotInputSchema>
export type ItemCategoryOption = z.infer<typeof itemCategoryOptionSchema>

/** Filters of the lots page as kept in the URL (Production 08 §5). */
export interface LotsFilters {
  search: string
  status: LotStatus | null
  categoryId: string | null
  page: number
}

// --- expiry review and returns (Production 21) ---------------------------------------------------

export type ExpiryAlert = z.infer<typeof expiryAlertSchema>

/** Body of POST /inventory/label-uses/{id}/return: the admin past the limit sends both (139). */
export interface LabelReturnPayload {
  quantity?: string
  password?: string
  justification?: string
}

// --- completion (Production 10) ----------------------------------------------------------------

export type ConsumedLot = z.infer<typeof consumedLotSchema>
export type OrderShelfLife = z.infer<typeof orderShelfLifeSchema>
export type OrderLot = z.infer<typeof orderLotSchema>

export interface CompletionPayload {
  actual_quantity: string
  conservation_mode_id?: string
  portioning?: { kind: 'whole' } | { kind: 'portions'; portion_quantity: string; portion_unit: Unit; portion_count: number }
}

// --- shared device (Production 19) ---------------------------------------------------------------

/** A cook of the device selection, in the LIFO order of the device (GET /operators). */
export type Operator = z.infer<typeof operatorSchema>

/** Who does a write on the device: the declared cook, plus the PIN on a protected action. */
export interface OperatorIdentity {
  operator_id: string
  pin?: string
}
