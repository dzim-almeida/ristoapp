// Form of the price dialog (Purchasing 04 §7.2): empty is valid, the link then has no price (D2)
import { z } from 'zod'

import { compareDecimal } from '@/shared/utils/decimal'

export const PRICE_MAX = '99999.9999' // mirror of UnitPrice (Inventory 53 §3)

export const priceFormSchema = z.object({
  price: z
    .string()
    .nullable()
    .refine((value) => value === null || compareDecimal(value, '0') > 0, 'Informe um preço maior que zero.')
    .refine((value) => value === null || compareDecimal(value, PRICE_MAX) <= 0, 'O preço pode ir até R$ 99.999,9999.'),
})
