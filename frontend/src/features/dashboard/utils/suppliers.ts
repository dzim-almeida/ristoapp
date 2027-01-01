// Who charged more than another supplier, in words (Dashboard 13 §5.3). No article before a name: its gender is unknown (D2)
import { compareDecimal } from '@/shared/utils/decimal'

import { UNIT_LABELS } from '../constants'
import type { Purchases, SupplierRow } from '../types'
import { shortDate } from './format'
import { comparedPrices } from './prices'

export type Suppliers = NonNullable<Purchases['suppliers']>

export function overpaidText({ overpaid_items_total: items, overpaid_value: total, top_overpaid: top }: Suppliers): string {
  if (items !== 1 || !top) return `${items} insumos custaram mais que em outro fornecedor.`
  const { supplier, reference_supplier: other, item, purchases } = top
  // The value is of everyone who charged more: naming only the largest one would not explain it
  if (total !== null && compareDecimal(total, top.overpaid_value) > 0) {
    const [, lowest] = comparedPrices(top.price, top.reference_price)
    return `Mais de um fornecedor cobrou acima do menor preço em ${item.name}: ${lowest}/${UNIT_LABELS[top.unit]}, de ${other.name}.`
  }
  if (purchases > 1) return `${supplier.name} cobrou mais que ${other.name} em ${item.name}, em ${purchases} compras.`

  const unit = UNIT_LABELS[top.unit]
  const [price, reference] = comparedPrices(top.price, top.reference_price)
  const date = top.reference_date ? ` em ${shortDate(top.reference_date)}` : ''
  return `${supplier.name} cobrou ${price}/${unit} em ${item.name}. ${other.name}, ${reference}/${unit}${date}.`
}

/** After the name of an item: ": R$ 39,00/kg, contra R$ 36,00/kg de Distribuidora Norte". */
export function overpaidItemText(row: SupplierRow['overpaid_items'][number]): string {
  const unit = UNIT_LABELS[row.unit]
  const [price, reference] = comparedPrices(row.price, row.reference_price)
  const date = row.reference_date ? ` em ${shortDate(row.reference_date)}` : ''
  return `: ${price}/${unit}, contra ${reference}/${unit} de ${row.reference_supplier.name}${date}`
}
