// Texts and small rules of the label reading dialog (Inventory 32 §9 and §12.7): pure functions.
import { toApiError } from '@/shared/api/errors'
import { compareDecimal } from '@/shared/utils/decimal'

import type { LabelUse, LotSituation, Unit } from './types'
import { formatQuantity } from './utils'

export interface RefusalText {
  title: string | null
  text: string
}

export interface RefusalContext {
  /** The returns of the reading the refusal is about (a labelled leftover changes the text). */
  returns?: LabelUse['returns']
  lotStatus?: LotSituation
  /** What can still be returned of the reading, display unit. */
  remaining?: string
  /** What the label is worth, display unit. */
  labelQuantity?: string | null
  unit?: Unit
  /** The shared device (Operational 10 §9): the admin returns in the app, not in a lot page. */
  device?: boolean
}

const quantityOf = (value: string | null | undefined, unit: Unit | undefined) =>
  value && unit ? formatQuantity(value, unit) : (value ?? '')

/** The texts of B01 and B02, one per code (§9). An unknown code falls back to `fallback`. */
export function refusalText(code: string, ctx: RefusalContext = {}, fallback = 'A leitura não foi gravada.'): RefusalText {
  switch (code) {
    case 'QR_UNKNOWN':
      return { title: 'QR Code desconhecido', text: 'Este QR Code não é de uma etiqueta do RistoApp.' }
    case 'LOT_NOT_FOUND':
    case 'PORTION_NOT_FOUND':
      return { title: null, text: 'Lote não encontrado.' }
    case 'LABEL_LOT_EXPIRED':
      return { title: 'Lote vencido. Não pode ser usado.', text: 'Só o descarte é permitido.' }
    case 'PORTION_REPLACED':
      return { title: 'Etiqueta trocada.', text: 'Leia a etiqueta nova, colada por cima desta.' }
    case 'PORTION_LABEL_PENDING':
      return { title: 'Etiqueta sem impressão confirmada.', text: 'Imprima e confirme a etiqueta para poder usar.' }
    case 'LABEL_ALREADY_USED':
      return { title: null, text: 'Esta etiqueta já saiu do estoque.' }
    case 'LABEL_QUANTITY_REQUIRED':
      return { title: null, text: 'Informe uma quantidade maior que zero.' }
    case 'LABEL_QUANTITY_EXCEEDS_LOT':
      return { title: null, text: 'A quantidade é maior do que há no lote. Confira e digite de novo.' }
    case 'LABEL_RETURN_EXPIRED':
      return {
        title: 'Passaram 12 horas da leitura.',
        text: ctx.device
          ? 'Só o administrador pode devolver, com senha, no app.'
          : 'Só o administrador pode devolver, com senha, no detalhe do lote.',
      }
    case 'LABEL_RETURN_COUNTED':
      return {
        title: 'Esta leitura é anterior a uma contagem validada.',
        text: 'Vale a contagem. Se a etiqueta apareceu, a próxima contagem corrige.',
      }
    case 'LABEL_RETURN_NOT_ALLOWED':
      if (ctx.returns?.some((entry) => entry.kind === 'leftover')) {
        return { title: 'A sobra desta porção já foi etiquetada.', text: 'Leia a etiqueta da sobra.' }
      }
      if (ctx.lotStatus === 'expired') return { title: 'Lote vencido não volta ao estoque.', text: 'Só o descarte é permitido.' }
      return { title: null, text: 'Esta leitura não pode ser devolvida.' }
    case 'LABEL_RETURN_EXCEEDS_USE':
      return { title: null, text: `Desta leitura você pode devolver até ${quantityOf(ctx.remaining, ctx.unit)}.` }
    case 'LABEL_LEFTOVER_INVALID':
      return { title: null, text: leftoverLimitText(ctx.labelQuantity ?? '', ctx.unit) }
    case 'NETWORK_ERROR':
      return { title: 'Sem conexão.', text: ctx.device ? 'Nada foi gravado. Tente de novo.' : 'A leitura não foi gravada. Tente de novo.' }
    default:
      return { title: null, text: fallback }
  }
}

export function leftoverLimitText(labelQuantity: string, unit?: Unit): string {
  return `A sobra tem que ser menor que a etiqueta (${quantityOf(labelQuantity, unit)}).`
}

/** Codes whose message goes under the quantity field instead of the feedback (§12.3). */
const QUANTITY_CODES = new Set([
  'LABEL_QUANTITY_REQUIRED',
  'LABEL_QUANTITY_INVALID',
  'LABEL_QUANTITY_EXCEEDS_LOT',
  'LABEL_RETURN_EXCEEDS_USE',
  'LABEL_LEFTOVER_INVALID',
])

export interface LabelError extends RefusalText {
  /** 'quantity': the message goes under the field of the panel. */
  field: 'quantity' | null
  code: string
}

/** An error of a write as the dialog shows it; LABEL_QUANTITY_INVALID keeps the API message. */
export function toLabelError(error: unknown, ctx: RefusalContext = {}): LabelError {
  const apiError = toApiError(error)
  const field = QUANTITY_CODES.has(apiError.code) || 'quantity' in apiError.fields ? 'quantity' : null
  if (apiError.code === 'LABEL_QUANTITY_INVALID') {
    return { code: apiError.code, field, title: null, text: apiError.fields.quantity ?? apiError.message }
  }
  const known = refusalText(apiError.code, ctx, apiError.message)
  return { code: apiError.code, field, ...known }
}

const TIME = new Intl.DateTimeFormat('pt-BR', { hour: '2-digit', minute: '2-digit' })
const DAY = new Intl.DateTimeFormat('pt-BR', { day: '2-digit', month: '2-digit' })

const sameLocalDay = (a: Date, b: Date) =>
  a.getFullYear() === b.getFullYear() && a.getMonth() === b.getMonth() && a.getDate() === b.getDate()

/** "hoje às 14:10" or "em 02/12 às 22:10". */
export function useMoment(iso: string, now: Date = new Date()): string {
  const at = new Date(iso)
  return sameLocalDay(at, now) ? `hoje às ${TIME.format(at)}` : `em ${DAY.format(at)} às ${TIME.format(at)}`
}

/** "06/12". */
export function shortDay(iso: string): string {
  return DAY.format(new Date(iso))
}

/** "06/12 às 08:32". */
export function dayAndTime(iso: string): string {
  const at = new Date(iso)
  return `${DAY.format(at)} às ${TIME.format(at)}`
}

/** "Porção 3 de 10" → "Porção 3" (A13). Other labels stay as they are. */
export function portionShort(label: string): string {
  return label.replace(/^(Porção \d+) de \d+$/, '$1')
}

/** Places a quantity is typed with: whole numbers in g and ml (LABEL_QUANTITY_INVALID). */
export function quantityPlaces(unit: Unit): number {
  return unit === 'g' || unit === 'ml' ? 0 : 3
}

/**
 * What is left of a reading: quantity − returned_quantity, exact (decimal text, 4 places at most).
 * Inventory 41: the API no longer sends remaining_quantity; the device still returns until Operational 13.
 */
export function remainingOf(use: Pick<LabelUse, 'quantity' | 'returned_quantity'>): string {
  const scaled = (value: string): bigint => {
    const [whole, fraction = ''] = value.split('.')
    return BigInt(whole + fraction.padEnd(4, '0').slice(0, 4))
  }
  const left = scaled(use.quantity) - scaled(use.returned_quantity)
  if (left <= 0n) return '0'
  const digits = left.toString().padStart(5, '0')
  const fraction = digits.slice(-4).replace(/0+$/, '')
  return fraction ? `${digits.slice(0, -4)}.${fraction}` : digits.slice(0, -4)
}

/** Client-side precheck of a return (the API decides): something is left and the reading is not reversed. */
export function canReturnUse(use: LabelUse): boolean {
  return !use.reversed && compareDecimal(remainingOf(use), '0') > 0
}

/** Client-side precheck of a labelled leftover: a return is possible and none was labelled yet (the API decides). */
export function canLabelLeftoverUse(use: LabelUse): boolean {
  return canReturnUse(use) && !use.returns.some((entry) => entry.kind === 'leftover')
}
