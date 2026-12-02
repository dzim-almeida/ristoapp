// Response of the CNPJ lookup (Auth 19 §4): always 200 with a status (Auth 22 §5)
import { z } from 'zod'

export const cnpjLookupStatusSchema = z.enum(['found', 'not_found', 'not_supported', 'unavailable'])

/** Same fields as the address of the sign-up: the screen sends it back as is (Auth 18 §4.1). */
export const companyAddressSchema = z.object({
  zip_code: z.string(),
  street: z.string(),
  number: z.string(),
  complement: z.string().nullable(),
  district: z.string(),
  city: z.string(),
  state: z.string(),
})

export const cnpjLookupResultSchema = z.object({
  status: cnpjLookupStatusSchema,
  corporate_name: z.string().nullable().default(null),
  trade_name: z.string().nullable().default(null),
  address: companyAddressSchema.nullable().default(null),
})
