// Item form: values, rules and payload (Inventory 07 §7.3). The rules are functions over the
// whole values, so the edition and the base unit change (Inventory 08 §7) compose the ones
// they need. Decimals are fixed-point text: compared with compareDecimal, never Number.
import { z } from 'zod'

import { compareDecimal } from '@/shared/utils/decimal'

import { ITEM_LIMITS, UNIT_TO_BASE } from '../constants'
import type { CreateItemPayload, ItemFormValues, NewItemSupplier, Unit } from '../types'
import { normalizeName } from '../utils'
import { supplierPriceFormSchema } from './item-supplier-form.schema'

type Issue = (message: string, path: (string | number)[]) => void

const SKU_PATTERN = /^[A-Za-z0-9 ._/-]*$/

export const itemFormDefaults = (): ItemFormValues => ({
  name: '',
  sku: '',
  description: '',
  groupId: null,
  categoryId: null,
  unit: null,
  initialQuantity: null,
  initialUnit: null,
  costMode: 'total',
  initialCost: null,
  minStock: null,
  maxStock: null,
  correctionFactor: '1.00',
  isResale: false,
  packages: [],
})

export const sameQuantity = (unit: Unit, other: Unit): boolean => UNIT_TO_BASE[unit].base === UNIT_TO_BASE[other].base

const isPositive = (value: string) => compareDecimal(value, '0') > 0
const above = (value: string, max: string) => compareDecimal(value, max) > 0

// --- rules ---------------------------------------------------------------------------------

/** Name, SKU, description, group and unit; the category is optional (Inventory 47). */
export function checkDetails(values: ItemFormValues, issue: Issue): void {
  const name = values.name.trim()
  if (name.length < 2) issue('Informe o nome do insumo.', ['name'])
  else if (name.length > ITEM_LIMITS.nameMax) issue('O nome pode ter no máximo 120 caracteres.', ['name'])
  const sku = values.sku.trim()
  if (sku.length > ITEM_LIMITS.skuMax) issue('O SKU pode ter no máximo 40 caracteres.', ['sku'])
  else if (!SKU_PATTERN.test(sku)) issue('Use letras, números, espaço e . _ / -.', ['sku'])
  if (values.description.trim().length > ITEM_LIMITS.descriptionMax) {
    issue('A descrição pode ter no máximo 1000 caracteres.', ['description'])
  }
  if (!values.groupId) issue('Escolha o grupo.', ['groupId'])
  if (!values.unit) issue('Escolha a unidade de medida.', ['unit'])
}

const DECIMAL_PLACES = (value: string) => value.split('.')[1]?.length ?? 0

/** Default correction factor: gross ÷ net, from 1,00 to 99,99 (Inventory 13 §6.2). */
export function checkCorrectionFactor(values: ItemFormValues, issue: Issue): void {
  const value = values.correctionFactor
  if (value === null) issue('Informe o fator de correção.', ['correctionFactor'])
  else if (compareDecimal(value, ITEM_LIMITS.correctionFactorMin) < 0) {
    issue('O fator de correção não pode ser menor que 1,00.', ['correctionFactor'])
  } else if (above(value, ITEM_LIMITS.correctionFactorMax)) {
    issue('O fator de correção pode ser no máximo 99,99.', ['correctionFactor'])
  } else if (DECIMAL_PLACES(value) > 2) issue('Use no máximo 2 casas decimais.', ['correctionFactor'])
}

/** Minimum and maximum, in the unit of measure. */
export function checkRange(values: ItemFormValues, issue: Issue): void {
  const { minStock, maxStock } = values
  if (minStock === null) issue('Informe o estoque mínimo.', ['minStock'])
  else if (above(minStock, ITEM_LIMITS.quantityMax)) issue('O estoque mínimo pode ser no máximo 999.999,999.', ['minStock'])
  if (maxStock === null) issue('Informe o estoque máximo.', ['maxStock'])
  else if (above(maxStock, ITEM_LIMITS.quantityMax)) issue('O estoque máximo pode ser no máximo 999.999,999.', ['maxStock'])
  else if (minStock !== null && compareDecimal(maxStock, minStock) <= 0) {
    issue('O máximo precisa ser maior que o mínimo.', ['maxStock'])
  }
}

/** Initial stock, its unit and its cost. */
export function checkInitialStock(values: ItemFormValues, issue: Issue): void {
  const { initialQuantity, initialUnit, initialCost, unit } = values
  if (initialQuantity === null) {
    issue('Informe o estoque inicial. Use 0 se não houver.', ['initialQuantity'])
    return
  }
  if (above(initialQuantity, ITEM_LIMITS.quantityMax)) {
    issue('O estoque inicial pode ser no máximo 999.999,999.', ['initialQuantity'])
  }
  const validUnit =
    initialUnit !== null &&
    (initialUnit.kind === 'unit'
      ? unit !== null && sameQuantity(initialUnit.unit, unit)
      : initialUnit.index < values.packages.length)
  if (!validUnit) issue('Escolha a unidade do estoque inicial.', ['initialUnit'])

  if (!isPositive(initialQuantity)) return // no stock, no cost (Inventory 02 D6)
  if (initialCost === null) {
    issue('Informe o custo do estoque inicial.', ['initialCost'])
  } else if (!isPositive(initialCost)) {
    issue('O custo precisa ser maior que zero.', ['initialCost'])
  } else if (values.costMode === 'total' && above(initialCost, ITEM_LIMITS.totalValueMax)) {
    issue('O valor total pode ser no máximo R$ 99.999.999,99.', ['initialCost'])
  } else if (values.costMode === 'unit_price' && above(initialCost, ITEM_LIMITS.unitPriceMax)) {
    issue('O preço pode ser no máximo R$ 99.999,9999.', ['initialCost'])
  }
}

/** Packages of the list: name, factor and unit of each row, no repeated names, up to 20. */
export function checkPackages(values: ItemFormValues, issue: Issue): void {
  if (values.packages.length > ITEM_LIMITS.packagesMax) issue('Cadastre no máximo 20 embalagens.', ['packages'])
  const seen = new Set<string>()
  values.packages.forEach((row, index) => {
    const name = row.name.trim()
    const key = normalizeName(name)
    if (!name) issue('Informe o nome da embalagem.', ['packages', index, 'name'])
    else if (name.length > ITEM_LIMITS.packageNameMax) issue('O nome pode ter no máximo 60 caracteres.', ['packages', index, 'name'])
    else if (seen.has(key)) issue('Já existe uma embalagem com este nome.', ['packages', index, 'name'])
    seen.add(key)
    if (row.factorQuantity === null || !isPositive(row.factorQuantity)) {
      issue('Informe quanto a embalagem contém.', ['packages', index, 'factorQuantity'])
    } else if (above(row.factorQuantity, ITEM_LIMITS.factorMax)) {
      issue('O fator pode ser no máximo 99.999,999.', ['packages', index, 'factorQuantity'])
    }
    if (!row.factorUnit || (values.unit !== null && !sameQuantity(row.factorUnit, values.unit))) {
      issue('Escolha uma unidade compatível com a unidade de medida.', ['packages', index, 'factorUnit'])
    }
  })
}

type Rule = (values: ItemFormValues, issue: Issue) => void

/** A form schema made of rules; the shape of the values is the same for every item form. */
export function itemSchemaOf(...rules: Rule[]): z.ZodType<ItemFormValues, ItemFormValues> {
  // The form always validates its own values: the input is ItemFormValues
  const values = z.custom<ItemFormValues>() as z.ZodType<ItemFormValues, ItemFormValues>
  return values.superRefine((current, ctx) => {
    const issue: Issue = (message, path) => ctx.addIssue({ code: 'custom', message, path })
    for (const rule of rules) rule(current, issue)
  })
}

export const itemFormSchema = itemSchemaOf(checkDetails, checkCorrectionFactor, checkInitialStock, checkRange, checkPackages)

// --- payload ---------------------------------------------------------------------------------

const blankToNull = (value: string): string | null => value.trim() || null

/** The body of POST /inventory/items (Inventory 02 §4.2); call it only with valid values. */
export function toCreateItemPayload(values: ItemFormValues): CreateItemPayload {
  const quantity = values.initialQuantity ?? '0'
  const choice = values.initialUnit
  const payload: CreateItemPayload = {
    name: values.name.trim(),
    sku: blankToNull(values.sku),
    group_id: values.groupId ?? '',
    category_id: values.categoryId,
    description: blankToNull(values.description),
    unit: values.unit as Unit,
    min_stock: values.minStock ?? '0',
    max_stock: values.maxStock ?? '0',
    packages: values.packages.map((row) => ({
      name: row.name.trim(),
      factor: { quantity: row.factorQuantity ?? '0', unit: row.factorUnit as Unit },
    })),
    initial_stock:
      choice?.kind === 'package'
        ? { quantity, package_index: choice.index }
        : { quantity, unit: choice?.kind === 'unit' ? choice.unit : (values.unit as Unit) },
    correction_factor: values.correctionFactor ?? '1.00',
    is_resale: values.isResale,
  }
  if (isPositive(quantity) && values.initialCost !== null) {
    payload.initial_cost =
      values.costMode === 'total' ? { total_value: values.initialCost } : { unit_price: values.initialCost }
  }
  return payload
}

/** The suppliers of the body; an empty list leaves the key out, so the body is the one of today (Inventory 58 §7). */
export function toSuppliersPayload(rows: NewItemSupplier[]): CreateItemPayload['suppliers'] {
  return rows.length ? rows.map((row) => ({ supplier_id: row.supplierId, price: row.price })) : undefined
}

/** The message of a price the API would refuse (zero or above the ceiling); null when it is fine. */
export function supplierPriceMessage(price: string | null): string | null {
  const result = supplierPriceFormSchema.safeParse({ price })
  return result.success ? null : (result.error.issues[0]?.message ?? null)
}

// --- notice brought to the overview (Inventory 07 §9.8) --------------------------------------

const noticeSchema = z.object({ inventoryNotice: z.string().min(1).optional() })

/** history.state → the notice of the page left behind, once. */
export function readInventoryNotice(state: unknown): string | null {
  const parsed = noticeSchema.safeParse(state ?? {})
  return parsed.success ? (parsed.data.inventoryNotice ?? null) : null
}
