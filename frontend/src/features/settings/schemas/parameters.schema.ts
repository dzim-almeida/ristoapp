// Operational parameters (Settings 01): the response and the form. Decimals travel as
// text, as everywhere in the app; the form repeats the backend bounds, never stricter.
import { z } from 'zod'

import { compareDecimal } from '@/shared/utils/decimal'

export const parametersSchema = z.object({
  confirmed: z.boolean(),
  effective_from: z.string().nullable(),
  cmv_profitable_below: z.string(),
  cmv_alert_above: z.string(),
  margin_critical_below: z.string(),
  margin_target_above: z.string(),
  default_markup: z.string(),
  critical_stock_percent: z.number().int(),
  expiring_soon_hours: z.number().int(),
})

const TWO_PLACES = /^\d+(\.\d{1,2})?$/

function decimalBetween(low: string, high: string, message: string) {
  return z
    .string()
    .refine((v) => TWO_PLACES.test(v) && compareDecimal(v, low) >= 0 && compareDecimal(v, high) <= 0, message)
}

function intBetween(low: number, high: number, message: string) {
  return z.string().refine((v) => /^\d+$/.test(v) && Number(v) >= low && Number(v) <= high, message)
}

const percent = () => decimalBetween('0.01', '99.99', 'Informe um percentual entre 0,01 e 99,99.')

export const parametersFormSchema = z
  .object({
    cmvProfitableBelow: percent(),
    cmvAlertAbove: percent(),
    marginTargetAbove: percent(),
    marginCriticalBelow: percent(),
    defaultMarkup: decimalBetween('1.00', '20.00', 'Informe um markup entre 1,00 e 20,00.'),
    criticalStockPercent: intBetween(1, 99, 'Informe um percentual inteiro entre 1 e 99.'),
    expiringSoonHours: intBetween(1, 720, 'Informe entre 1 e 720 horas.'),
    reason: z.string().max(300, 'O motivo pode ter no máximo 300 caracteres.'),
  })
  // The same order rules as the backend (Settings 01 §4.2), checked when both are valid
  .refine(
    (v) => !TWO_PLACES.test(v.cmvProfitableBelow) || !TWO_PLACES.test(v.cmvAlertAbove) || compareDecimal(v.cmvProfitableBelow, v.cmvAlertAbove) < 0,
    { path: ['cmvAlertAbove'], message: 'O alerta de CMV precisa ser maior que o limite rentável.' },
  )
  .refine(
    (v) => !TWO_PLACES.test(v.marginCriticalBelow) || !TWO_PLACES.test(v.marginTargetAbove) || compareDecimal(v.marginCriticalBelow, v.marginTargetAbove) < 0,
    { path: ['marginTargetAbove'], message: 'A meta de margem precisa ser maior que o limite crítico.' },
  )

export type ParametersFormValues = z.infer<typeof parametersFormSchema>
