// Price and link forms of the item detail (Inventory 56 §7.2)
import { z } from 'zod'

import { compareDecimal } from '@/shared/utils/decimal'

export const SUPPLIER_PRICE_MAX = '99999.9999' // mirror of UnitPrice (Inventory 53 §3)

/** The price of the link dialogs: empty (null) is valid, the link then has no price. */
export const supplierPriceFormSchema = z.object({
  price: z
    .string()
    .nullable()
    .refine((value) => value === null || compareDecimal(value, '0') > 0, 'Informe um preço maior que zero.')
    .refine((value) => value === null || compareDecimal(value, SUPPLIER_PRICE_MAX) <= 0, 'O preço pode ir até R$ 99.999,9999.'),
})

/** "Vincular fornecedor": the chosen supplier is required. */
export const linkSupplierFormSchema = supplierPriceFormSchema.extend({
  supplierId: z.uuid('Escolha o fornecedor.'),
})
