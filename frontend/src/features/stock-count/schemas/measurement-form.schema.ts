// The measurements of one item (Stock-Count 10 §7): 1 to 20 rows, each a quantity with a unit or a
// package. A blank quantity is not a measurement: the item is not sent until every row has one (D2).
import { z } from 'zod'

import { MEASUREMENTS_MAX } from '../constants'
import { unitSchema } from './item.schema'

export const measurementRowSchema = z
  .object({
    quantity: z
      .string('Informe a quantidade.')
      .regex(/^\d+(\.\d{1,3})?$/, 'Use um número positivo com até 3 casas decimais.'),
    unit: unitSchema.nullable(),
    packageId: z.uuid().nullable(),
  })
  .refine((row) => (row.unit === null) !== (row.packageId === null), 'Escolha a unidade ou a embalagem.')

export const measurementRowsSchema = z
  .array(measurementRowSchema)
  .min(1, 'Informe ao menos uma medição.')
  .max(MEASUREMENTS_MAX, `O item pode ter até ${MEASUREMENTS_MAX} medições.`)

/** A row of the form: the quantity is null while blank. */
export interface MeasurementRowValues {
  quantity: string | null
  unit: z.infer<typeof unitSchema> | null
  packageId: string | null
}

export interface MeasurementsBody {
  version: number
  /** Empty: a semi-prepared item with no label (Stock-Count 15 D1). */
  measurements: ({ quantity: string; unit: z.infer<typeof unitSchema> } | { quantity: string; package_id: string })[]
  /** "Medir de novo" after ITEM_MOVED_WHILE_MEASURING: drops the parts and the marker. */
  restart?: boolean
}

/** The PATCH body, or null while a row is blank or invalid (nothing to send yet). */
export function toMeasurementsBody(version: number, rows: MeasurementRowValues[]): MeasurementsBody | null {
  const parsed = measurementRowsSchema.safeParse(rows)
  if (!parsed.success) return null
  return {
    version,
    measurements: parsed.data.map((row) => (row.packageId ? { quantity: row.quantity, package_id: row.packageId } : { quantity: row.quantity, unit: row.unit! })),
  }
}
