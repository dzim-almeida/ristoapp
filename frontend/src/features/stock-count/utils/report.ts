// The report of the count (Stock-Count 21).
import { formatDecimal } from '@/shared/utils/decimal'
import { formatDate } from './days'
import { instantTime } from './executions'

/** The class of an item in the report: how the recipes use it (count decision 118). */
export const REPORT_USE_LABELS: Record<'direct' | 'sub_recipe_only', string> = {
  direct: 'Uso direto em prato',
  sub_recipe_only: 'Só em preparos',
}

const SALES_GAP_TEXTS: Record<string, string> = {
  missing_days: 'faltam vendas de alguns dias',
  empty_window: 'sem um dia inteiro entre as contagens',
  crossing_posting: 'um lançamento de vendas cruza a contagem',
  sales_day_unconfirmed: 'dia de vendas não confirmado',
  unconfirmed_overlap: 'período de vendas repetido',
  no_previous_count: 'primeira contagem do insumo',
}

/** Why the sales are not compared; a code the screen does not know is the generic text (§8). */
export function salesGapText(gap: string | undefined): string {
  return (gap && SALES_GAP_TEXTS[gap]) || 'sem vendas para comparar'
}

/** "27.83" → "27,8%". */
export const percentText = (value: string): string => `${formatDecimal(value, { maxPlaces: 1 })}%`

/** "22/11 às 22:40". */
export const dayTime = (instant: string): string => `${formatDate(instant).slice(0, 5)} às ${instantTime(instant)}`
