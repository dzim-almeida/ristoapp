// Responses of the supplier routes, mirroring Inventory 52 §5 (Purchasing 01 §7.1)
import { z } from 'zod'

export const SUPPLIER_NAME_MAX = 120 // mirror of the API
export const SUPPLIER_DESCRIPTION_MAX = 500
export const VENDOR_NAME_MAX = 150
export const VENDORS_PER_SUPPLIER_MAX = 10

export const vendorSchema = z.object({
  id: z.uuid(),
  name: z.string().min(1),
  phone: z.string(), // digits only; the screen formats it
  is_primary: z.boolean(),
})

export const supplierListEntrySchema = z.object({
  id: z.uuid(),
  name: z.string().min(1),
  is_active: z.boolean(),
  primary_vendor: vendorSchema.nullable(),
  vendor_count: z.number().int().nonnegative(),
  item_count: z.number().int().nonnegative(),
  updated_at: z.iso.datetime({ offset: true }),
})

export const supplierSchema = z.object({
  id: z.uuid(),
  name: z.string().min(1),
  description: z.string().nullable(),
  is_active: z.boolean(),
  vendors: z.array(vendorSchema), // primary first, then by name
  item_count: z.number().int().nonnegative(),
  created_at: z.iso.datetime({ offset: true }),
  updated_at: z.iso.datetime({ offset: true }),
})
