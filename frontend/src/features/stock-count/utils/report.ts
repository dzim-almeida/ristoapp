// The report of the count (Stock-Count 21).
import { addDecimal, formatDecimal } from '@/shared/utils/decimal'
import { formatDate } from './days'
import { instantTime } from './executions'

/** The class of an item in the report: how the recipes use it (count decision 118). */
export const REPORT_USE_LABELS: Record<'direct' | 'sub_recipe_only', string> = {
  direct: 'Uso direto em prato',
  sub_recipe_only: 'Só em sub-receita',
}

const SALES_GAP_TEXTS: Record<string, string> = {
  missing_days: 'faltam vendas de alguns dias',
  empty_window: 'sem um dia inteiro entre as contagens',
  crossing_posting: 'um lançamento de vendas cruza a contagem',
}

/** Why the sales are not compared; a code the screen does not know is the generic text (§8). */
export function salesGapText(gap: string | undefined): string {
  return (gap && SALES_GAP_TEXTS[gap]) || 'sem vendas para comparar'
}

/** "27.83" → "27,8%". */
export const percentText = (value: string): string => `${formatDecimal(value, { maxPlaces: 1 })}%`

/** Exact sum of values in R$, 2 places. */
export const sumMoney = (values: string[]): string => values.reduce((total, value) => addDecimal(total, value, 2), '0.00')

/** "22/11 às 22:40". */
export const dayTime = (instant: string): string => `${formatDate(instant).slice(0, 5)} às ${instantTime(instant)}`

/** A line of the week cascade (G01f): what it adds or takes, in R$. */
export interface CascadeLine {
  key: string
  label: string
  caption: string
  /** The value with the sign it has in the total. */
  value: string
}
