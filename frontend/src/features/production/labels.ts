// Lot → labels of the browser print (Production 08 §9.3). Pure: the company name and the origin of
// the QR link come from whoever calls (the session, decision 91; window.location).
import type { PrintableLabel } from '@/shared/composables/useLabelPrint'
import { formatDecimal } from '@/shared/utils/decimal'

import { UNIT_LABELS } from './constants'
import type { LotLabel, LotLabels } from './types'
import { formatQuantity } from './utils'

const SHORT_DATE_TIME = new Intl.DateTimeFormat('pt-BR', {
  day: '2-digit',
  month: '2-digit',
  year: '2-digit',
  hour: '2-digit',
  minute: '2-digit',
})

/** "2026-11-03T17:32:00Z" → "03/11/26 14:32", in the browser's time zone. */
export const shortDateTime = (iso: string): string => SHORT_DATE_TIME.format(new Date(iso)).replace(',', '')

/** "2.000" → "2", "1.500" → "1.5": the quantity of the QR, display only (decision 65). */
const plainQuantity = (value: string): string => (value.includes('.') ? value.replace(/0+$/, '').replace(/\.$/, '') : value)

/** The QR link of a label: the lot and the portion (decision 79). */
export function labelQrValue(origin: string, lotId: string, portionNumber: number, quantity: string, unit: LotLabels['unit']): string {
  const params = new URLSearchParams({ p: String(portionNumber), q: `${plainQuantity(quantity)}${UNIT_LABELS[unit]}` })
  return `${origin}/l/${lotId}?${params.toString()}`
}

export function lotLabels(source: LotLabels, labels: LotLabel[], companyName: string, origin: string): PrintableLabel[] {
  const lotQuantity = `${formatDecimal(source.lot_quantity)} ${UNIT_LABELS[source.unit]}`
  return labels.map((label) => ({
    key: label.portion_id,
    title: `${source.item_name.toUpperCase()} - ${formatQuantity(label.quantity, source.unit)}`,
    lotLine: `Lote ${source.code}`,
    portionLine: label.label,
    producedLine: `Fabricação: ${shortDateTime(source.produced_at)}`,
    expiryLine: `VALIDADE ${shortDateTime(source.expires_at)}`,
    conservationLine: `${source.conservation_mode_name} (${source.temperature_range})`,
    qrValue: labelQrValue(origin, source.lot_id, label.portion_number, label.quantity, source.unit),
    footerLines: [`Resp.: ${source.responsible_name} · Lote ${lotQuantity}`, companyName],
  }))
}
