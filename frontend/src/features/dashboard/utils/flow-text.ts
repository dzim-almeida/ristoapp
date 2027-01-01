// The account of a group or an item, in words (Dashboard 11 §4.1)
import { compareDecimal } from '@/shared/utils/decimal'

import type { Flow, GroupRef } from '../types'
import { wholeMoney } from './format'

/** Of a negative CMV; in the preparations it is normal, and nothing is said. */
export const COUNTED_TOO_MUCH = 'Contou mais do que deveria haver. Revise a contagem.'

export const isNegative = (value: string): boolean => compareDecimal(value, '0') < 0

/** "+ ajuste de custo R$ 300", "− ajuste de custo R$ 300" or nothing. */
function extra(label: string, value: string): string {
  if (compareDecimal(value, '0') === 0) return ''
  return isNegative(value) ? ` − ${label} ${wholeMoney(value.slice(1))}` : ` + ${label} ${wholeMoney(value)}`
}

/** What enters a flow besides the stock and the purchases: " + ajuste de custo R$ 300", or nothing. */
const extrasOf = (flow: Flow): string =>
  extra('ajuste de custo', flow.cost_adjustments_value) +
  extra('saldo inicial', flow.initial_balance_value) +
  extra('mudança em ciclos fora dos dados', flow.outside_change_value)

// The sentence breaks between its parts, never inside an amount nor before the dot
const unbroken = (text: string): string => text.replaceAll('R$ ', 'R$\u00a0')

/** What the columns of a table do not say of a row: without it the account does not add up. Null when they say it all. */
export function flowNote(flow: Flow, kind: GroupRef['kind']): string | null {
  const made = kind === 'preparations' ? `Produzido ${wholeMoney(flow.produced_value ?? '0')} · saiu ${wholeMoney(flow.left_value ?? '0')}` : ''
  return unbroken(made + extrasOf(flow)).trim() || null
}

/** In the total the final stock is one more part of the sum that gives the CMV; in a group it only follows it. */
export function flowText(flow: Flow, kind: GroupRef['kind'] | 'total'): string {
  const came =
    kind === 'preparations'
      ? `+ produzido ${wholeMoney(flow.produced_value ?? '0')} − saiu ${wholeMoney(flow.left_value ?? '0')}`
      : `+ compras ${wholeMoney(flow.purchases_value)}`
  const text = `Estoque inicial ${wholeMoney(flow.opening_value)} ${came}${extrasOf(flow)}${kind === 'total' ? ' −' : '\u00a0·'} estoque final ${wholeMoney(flow.closing_value)}`
  return unbroken(text)
}
