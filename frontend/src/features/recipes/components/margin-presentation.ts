// How each margin band reads under the bar (Tech-spec 07 §9.4). The texts of "regular" and
// "critical" are proposed by the spec: the Figma draws only the reached target (398:921).
import type { Health, MarginBand } from '../types'

export interface MarginPresentation {
  /** The band in the badge after the percent ("ÓTIMO"). */
  label: string
  lead: string
  message: string
  /** Text color of the percent, the target reached and the lead. */
  textClass: string
  /** Color of the bar and of the dot. */
  barClass: string
}

export const MARGIN_PRESENTATION: Record<MarginBand, MarginPresentation> = {
  target: {
    label: 'Ótimo',
    lead: 'Excelente margem:',
    message: 'o preço de venda cobre todos os custos diretos, adicionais e gera retorno operacional saudável para a operação.',
    textClass: 'text-success-text',
    barClass: 'bg-success',
  },
  regular: {
    label: 'Regular',
    lead: 'Margem aceitável:',
    message: 'o preço de venda cobre os custos, com pouca folga para imprevistos.',
    textClass: 'text-amber',
    barClass: 'bg-amber',
  },
  critical: {
    label: 'Crítico',
    lead: 'Margem crítica:',
    message: 'o preço de venda não cobre os custos com folga. Revise o preço ou os custos.',
    textClass: 'text-danger',
    barClass: 'bg-danger',
  },
}

export const NO_PRICE_MESSAGE = 'Informe o preço de venda para ver a composição do preço e a margem.'

export const INCOMPLETE_COST_MESSAGE = 'Complete os custos para ver a composição do preço e a margem.'

/** CMV and margin measure different things: when they disagree, why, in place of the text of the band (review R7). */
export const OPPOSITE_MESSAGES: Partial<Record<Health, Partial<Record<MarginBand, string>>>> = {
  alert: {
    target: 'Os insumos pesam no preço, mas os outros custos são baixos e a margem fica boa. Confira se falta lançar mão de obra ou gastos.',
  },
  profitable: {
    critical: 'Os insumos custam pouco, mas mão de obra e gastos consomem o lucro. Reveja esses custos ou o preço.',
  },
}
