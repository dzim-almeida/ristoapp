// Base unit change (Inventory 08 §7.2): the part of the registration that depends on the unit,
// with the same rules, and a unit of another quantity.
import { UNIT_TO_BASE } from '../constants'
import type { BaseUnit, BaseUnitChangePayload } from '../types'
import { checkInitialStock, checkPackages, checkRange, itemSchemaOf, toCreateItemPayload } from './item-form.schema'

type Rule = Parameters<typeof itemSchemaOf>[number]

/** currentBase is read on every check: the page knows it only after the item arrives. */
export function baseUnitChangeSchema(currentBase: () => BaseUnit | null) {
  const checkNewUnit: Rule = (values, issue) => {
    if (!values.unit) issue('Escolha a unidade de medida.', ['unit'])
    else if (UNIT_TO_BASE[values.unit].base === currentBase()) issue('Escolha uma unidade de outra grandeza.', ['unit'])
  }
  return itemSchemaOf(checkNewUnit, checkInitialStock, checkRange, checkPackages)
}

/** The body of Inventory 04 §4.5; call it only with valid values. */
export function toBaseUnitChangePayload(values: Parameters<typeof toCreateItemPayload>[0]): BaseUnitChangePayload {
  const { unit, min_stock, max_stock, packages, initial_stock, initial_cost } = toCreateItemPayload(values)
  return { unit, min_stock, max_stock, packages, initial_stock, ...(initial_cost ? { initial_cost } : {}) }
}
