// Lot → labels of the browser print (Production 08 §9.3), shared by production and the device
// label reading (Operational 10 D6). Pure: the company name and the origin of the QR link come from
// whoever calls (the session, decision 91; window.location).
import type { PrintableLabel } from '@/shared/composables/useLabelPrint'

import { formatDecimal } from './decimal'

type LabelUnit = 'kg' | 'g' | 'l' | 'ml' | 'un'

const UNIT_LABELS: Record<LabelUnit, string> = { kg: 'kg', g: 'g', l: 'L', ml: 'ml', un: 'un' }

/** The lot as the print needs it: a structural subset of GET /lots/{id}/labels. */
export interface LabelSource {
  lot_id: string
  code: string
  item_name: string
  unit: LabelUnit
  produced_at: string
  expires_at: string
  conservation_mode_name: string
  temperature_range: string
  responsible_name: string
  lot_quantity: string
}

/** A label of the lot to print. */
export interface LabelPortion {
  portion_id: string
  portion_number: number
  label: string
  quantity: string
}

const formatQuantity = (value: string, unit: LabelUnit) => `${formatDecimal(value)} ${UNIT_LABELS[unit]}`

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
export function labelQrValue(origin: string, lotId: string, portionNumber: number, quantity: string, unit: LabelUnit): string {
  const params = new URLSearchParams({ p: String(portionNumber), q: `${plainQuantity(quantity)}${UNIT_LABELS[unit]}` })
  return `${origin}/l/${lotId}?${params.toString()}`
}

export function lotLabels(source: LabelSource, labels: LabelPortion[], companyName: string, origin: string): PrintableLabel[] {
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
