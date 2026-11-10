// How each margin band reads under the bar (Tech-spec 07 §9.4). The texts of "regular" and
// "critical" are proposed by the spec: the Figma draws only the reached target (398:921).
import type { MarginBand } from '../types'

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
    message: 'o preço no cardápio cobre todos os custos diretos, adicionais e gera retorno operacional saudável para a operação.',
    textClass: 'text-success-text',
    barClass: 'bg-success',
  },
  regular: {
    label: 'Regular',
    lead: 'Margem aceitável:',
    message: 'o preço no cardápio cobre os custos, com pouca folga para imprevistos.',
    textClass: 'text-amber',
    barClass: 'bg-amber',
  },
  critical: {
    label: 'Crítico',
    lead: 'Margem crítica:',
    message: 'o preço no cardápio não cobre os custos com folga. Revise o preço ou os custos.',
    textClass: 'text-danger',
    barClass: 'bg-danger',
  },
}

export const NO_PRICE_MESSAGE = 'Informe o preço no cardápio para ver a composição do preço e a margem.'
