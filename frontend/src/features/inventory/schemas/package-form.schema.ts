// Dialog of one package of a saved item (Inventory 08 §7.3): the rules of a row of the
// registration, plus a name not used by another package of the item.
import { z } from 'zod'

import type { PackageFormRow, PackagePayload, Unit } from '../types'
import { normalizeName } from '../utils'
import { checkPackages, itemFormDefaults } from './item-form.schema'

export interface PackageFormContext {
  /** Unit of measure of the item: the factor unit must be of the same quantity. */
  unit: Unit
  /** Names of the other packages, active and inactive (the API refuses them too). */
  otherNames: string[]
}

export function packageFormSchema(context: PackageFormContext): z.ZodType<PackageFormRow, PackageFormRow> {
  const taken = new Set(context.otherNames.map(normalizeName))
  // The dialog always validates its own values: the input is PackageFormRow
  const values = z.custom<PackageFormRow>() as z.ZodType<PackageFormRow, PackageFormRow>
  return values.superRefine((row, ctx) => {
    // A list of one row: the same rules as the registration, with the row path dropped
    checkPackages({ ...itemFormDefaults(), unit: context.unit, packages: [row] }, (message, path) =>
      ctx.addIssue({ code: 'custom', message, path: path.slice(2) }),
    )
    const name = row.name.trim()
    if (name && taken.has(normalizeName(name))) {
      ctx.addIssue({ code: 'custom', message: 'Este insumo já tem uma embalagem com este nome.', path: ['name'] })
    }
  })
}

/** Call it only with valid values. */
export function toPackagePayload(row: PackageFormRow): PackagePayload {
  return { name: row.name.trim(), factor: { quantity: row.factorQuantity ?? '0', unit: row.factorUnit as Unit } }
}
