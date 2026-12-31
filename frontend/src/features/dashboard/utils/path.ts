// The lines of "CMV do período por caminho" and what they say (Dashboard 10 §4.1)
import { compareDecimal } from '@/shared/utils/decimal'

import { type ChartColor, PATH_COLORS } from '../constants'
import type { Cmv } from '../types'
import { plural, wholeMoney } from './format'

type Path = NonNullable<Cmv['path']>

export interface PathLine {
  key: keyof typeof PATH_COLORS
  label: string
  hint: string
  /** The value as the screen shows it. */
  text: string
  /** null: the sales, while they cannot be compared. */
  amount: string | null
  color: ChartColor
  hatched: boolean
}

/** Why the sales have no value; what went out by them is in "Saída sem registro". */
function salesGap(sales: Cmv['sales']): { text: string; hint: string } {
  if (sales?.status === 'never_posted') return { text: 'Não lançadas', hint: 'O que saiu pelas vendas fica em "Saída sem registro"' }
  if (sales?.status === 'off') {
    return { text: 'Não comparadas', hint: 'A comparação com vendas está desligada. O que saiu por elas fica em "Saída sem registro"' }
  }
  const text = 'Incompletas'
  // The same reason the notice of the page gives
  const reason = sales?.reasons[0]
  if (sales && reason === 'missing_days') {
    return { text, hint: `Faltam vendas de ${plural(sales.missing_days_count, 'dia', 'dias')}. O que saiu por elas fica em "Saída sem registro"` }
  }
  if (sales && reason === 'crossing_posting' && sales.crossing_postings.length === 1) {
    return { text, hint: 'Um lançamento cobre dois períodos. O que saiu pelas vendas fica em "Saída sem registro"' }
  }
  return { text, hint: 'As vendas do período estão incompletas. O que saiu por elas fica em "Saída sem registro"' }
}

export function pathLines(path: Path, sales: Cmv['sales']): PathLine[] {
  const line = (key: PathLine['key'], amount: string, label: string, hint: string): PathLine => ({
    key,
    label,
    hint,
    text: wholeMoney(amount),
    amount,
    color: PATH_COLORS[key].color,
    hatched: 'hatched' in PATH_COLORS[key],
  })
  const restHint = (hint: string): string =>
    compareDecimal(path.unexplained, '0') < 0 ? 'Saiu menos do que o registrado. Revise as fichas e a contagem' : hint

  return [
    path.sales === null
      ? { ...line('sales', '0', 'Vendas', ''), ...salesGap(sales), amount: null }
      : line('sales', path.sales, 'Vendas', 'Insumos que vão direto ao prato e itens de revenda, pelas fichas'),
    line('production', path.production, 'Produção', 'Preparos da cozinha que saíram do estoque'),
    line('losses', path.losses, 'Perdas registradas', 'Com ou sem causa informada'),
    ...(compareDecimal(path.adjustments, '0') === 0
      ? []
      : [line('adjustments', path.adjustments, 'Ajustes e outras saídas', 'Ajustes de estoque e saídas por outros motivos')]),
    path.sales === null
      ? line('unrecorded', path.unexplained, 'Saída sem registro', restHint('Saiu do estoque sem venda, preparo ou perda registrada'))
      : line('unexplained', path.unexplained, 'Não explicado', restHint('O resto: porção maior, ficha desatualizada ou saída não registrada')),
  ]
}
