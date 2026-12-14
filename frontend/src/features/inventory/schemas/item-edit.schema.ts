// Edition of a saved item (Inventory 08 §7.1): the registration rules that do not touch the
// stock, composed from item-form.schema, and a body with only what changed.
import { compareDecimal } from '@/shared/utils/decimal'

import type { Item, ItemFormValues, UpdateItemPayload } from '../types'
import { convertDisplayQuantity } from '../utils'
import { checkCorrectionFactor, checkDetails, checkRange, itemFormDefaults, itemSchemaOf } from './item-form.schema'

export function itemEditSchemaFor(saved: () => Item | undefined) {
  return itemSchemaOf(checkDetails, checkCorrectionFactor, (values, issue) => {
    const item = saved()
    if (item && (item.min_stock === null || item.max_stock === null)) {
      const minimum = item.min_stock !== null && values.unit ? convertDisplayQuantity(item.min_stock, item.unit, values.unit) : item.min_stock
      const maximum = item.max_stock !== null && values.unit ? convertDisplayQuantity(item.max_stock, item.unit, values.unit) : item.max_stock
      if (sameDecimal(values.minStock, minimum) && sameDecimal(values.maxStock, maximum)) return
    }
    checkRange(values, issue)
  })
}

export const itemEditSchema = itemEditSchemaFor(() => undefined)

/** The form starts from the item as the API answers it (range in the display unit). */
export function itemEditValues(item: Item): ItemFormValues {
  return {
    ...itemFormDefaults(),
    name: item.name,
    sku: item.sku ?? '',
    description: item.description ?? '',
    groupId: item.group.id,
    categoryId: item.category?.id ?? null,
    unit: item.unit,
    minStock: item.min_stock,
    maxStock: item.max_stock,
    correctionFactor: item.correction_factor,
    isResale: item.is_resale,
  }
}

const blankToNull = (value: string): string | null => value.trim() || null
const sameDecimal = (value: string | null, saved: string | null) =>
  value === saved || (value !== null && saved !== null && compareDecimal(value, saved) === 0)

/** {} when nothing changed: the save stays disabled (§7.1). */
export function toUpdateItemPayload(item: Item, values: ItemFormValues): UpdateItemPayload {
  const payload: UpdateItemPayload = {}
  const name = values.name.trim()
  // The name of a semi-prepared item belongs to its recipe (Inventory 13 §6.3)
  if (name !== item.name && item.kind !== 'semi_prepared') payload.name = name
  const sku = blankToNull(values.sku)
  if (sku !== item.sku) payload.sku = sku
  const description = blankToNull(values.description)
  if (description !== item.description) payload.description = description
  // A semi-prepared item takes group and category from its recipe (Inventory 47 decision 10)
  if (item.kind !== 'semi_prepared') {
    if (values.groupId && values.groupId !== item.group.id) payload.group_id = values.groupId
    // null clears the category (Inventory 47 §4.2)
    if (values.categoryId !== (item.category?.id ?? null)) payload.category_id = values.categoryId
  }
  if (values.correctionFactor !== null && !sameDecimal(values.correctionFactor, item.correction_factor)) {
    payload.correction_factor = values.correctionFactor
  }
  // The API refuses the flag on a semi-prepared item (Inventory 25 D1)
  if (values.isResale !== item.is_resale && item.kind !== 'semi_prepared') payload.is_resale = values.isResale

  const unitChanged = values.unit !== null && values.unit !== item.unit
  if (unitChanged) payload.unit = values.unit!
  // The range goes whole (the API checks max > min without reading the database), and with
  // the unit, because the screen already converted it (D8)
  const rangeChanged = !sameDecimal(values.minStock, item.min_stock) || !sameDecimal(values.maxStock, item.max_stock)
  if ((unitChanged || rangeChanged) && values.minStock !== null && values.maxStock !== null) {
    payload.min_stock = values.minStock
    payload.max_stock = values.maxStock
  }
  return payload
}
