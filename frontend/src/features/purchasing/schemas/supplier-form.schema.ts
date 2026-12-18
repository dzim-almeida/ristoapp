// Form of the supplier (Purchasing 02 §7), shared with the edit form (Purchasing 03)
import { z } from 'zod'

import { isValidPhone, normalizePhone } from '@/shared/utils/phone'

import type { SupplierFormValues, VendorFormRow, VendorRowErrors } from '../types'
import { SUPPLIER_DESCRIPTION_MAX, SUPPLIER_NAME_MAX, VENDOR_NAME_MAX, VENDORS_PER_SUPPLIER_MAX } from './supplier.schema'

const NAME_RANGE = 'O nome deve ter de 2 a 120 caracteres.'

export const vendorRowSchema = z.object({
  key: z.string(), // local id of the line, for v-for only
  id: z.string().nullable(), // the vendor id when editing (Purchasing 03); null for a new row
  name: z
    .string()
    .trim()
    .min(2, 'Informe o nome do vendedor.')
    .max(VENDOR_NAME_MAX, 'O nome pode ter no máximo 150 caracteres.'),
  phone: z.string().refine((value) => isValidPhone(normalizePhone(value)), 'Telefone inválido. Informe DDD e número.'),
  is_primary: z.boolean(),
})

export const supplierFormSchema = z.object({
  name: z.string().trim().min(1, 'Informe o nome do fornecedor.').min(2, NAME_RANGE).max(SUPPLIER_NAME_MAX, NAME_RANGE),
  description: z.string().max(SUPPLIER_DESCRIPTION_MAX, 'A descrição pode ter no máximo 500 caracteres.'),
  vendors: z.array(vendorRowSchema).max(VENDORS_PER_SUPPLIER_MAX, 'Cada fornecedor pode ter até 10 vendedores.'),
})

export const supplierEditSchema = supplierFormSchema.extend({ is_active: z.boolean() })

export const supplierFormDefaults: SupplierFormValues = { name: '', description: '', vendors: [] }

/** First message of each field of each vendor line: what the editor shows under the fields (D4). */
export function vendorRowErrors(rows: VendorFormRow[]): VendorRowErrors {
  return rows.map((row) => {
    const result = vendorRowSchema.safeParse(row)
    const errors: { name?: string; phone?: string } = {}
    if (!result.success) {
      for (const issue of result.error.issues) {
        const field = issue.path[0]
        if ((field === 'name' || field === 'phone') && !errors[field]) errors[field] = issue.message
      }
    }
    return errors
  })
}
