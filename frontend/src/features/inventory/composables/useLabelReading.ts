// The state and the writes of the "Ler etiqueta" dialog of the app (Inventory 32 §10.3 and §12):
// each reading writes at once (D2); the panels only emit what the person chose (revision 3).
import { useQueryClient } from '@tanstack/vue-query'
import { computed, ref, shallowRef } from 'vue'

import { toApiError } from '@/shared/api/errors'
import type { LabelReadingRequest } from '@/shared/composables/useLabelReading'
import { compareDecimal } from '@/shared/utils/decimal'

import { inventoryKeys } from '../constants'
import { leftoverLimitText, refusalText, toLabelError, type RefusalContext } from '../label-reading'
import { inventoryService } from '../service'
import type { LabelInfo, LabelUse, LotByCode, LotRef } from '../types'
import { formatQuantity } from '../utils'
import { useDiscardItemLot } from './useItemLots'

/** A reading of this session: "Lidas agora". */
export interface ReadEntry {
  key: number
  use: LabelUse
  itemName: string
  /** A whole lot: "{item} · Lote inteiro", and undoing returns what is left. */
  whole: boolean
  /** The leftover labelled, display unit; it ends the reading (Inventory 30 D3). */
  leftover: string | null
}

export type Panel =
  | { kind: 'scan' }
  | { kind: 'whole'; info: LabelInfo; tab: 'take' | 'return' }
  | { kind: 'return'; info: LabelInfo; use: LabelUse }
  | { kind: 'returned'; use: LabelUse; correctedLot: LotRef }
  | { kind: 'leftover'; entry: ReadEntry }
  | { kind: 'discard'; info: LabelInfo }

export interface Feedback {
  tone: 'success' | 'warning' | 'danger'
  title: string
  text: string | null
  action?: { kind: 'discard'; info: LabelInfo } | { kind: 'undo'; entry: ReadEntry } | { kind: 'lot'; lotId: string }
}

export interface Correction {
  useId: string
  orderCode: string
}

export function useLabelReading() {
  const queryClient = useQueryClient()
  const discarding = useDiscardItemLot()

  const panel = shallowRef<Panel>({ kind: 'scan' })
  const feedback = shallowRef<Feedback | null>(null)
  const entries = ref<ReadEntry[]>([])
  const pending = ref(false)
  const changed = ref(false)
  /** The message under the quantity field of the open panel. */
  const fieldError = ref<string | null>(null)
  const order = shallowRef<{ id: string; code: string } | null>(null)
  const correction = shallowRef<Correction | null>(null)
  const lookup = shallowRef<{ lot: LotByCode | null; error: string | null }>({ lot: null, error: null })
  let next = 0

  const busy = computed(() => pending.value || discarding.pending.value)

  function reset(request: LabelReadingRequest | null = null): void {
    panel.value = { kind: 'scan' }
    feedback.value = null
    entries.value = []
    changed.value = false
    fieldError.value = null
    correction.value = null
    lookup.value = { lot: null, error: null }
    order.value = request && 'order' in request ? request.order : null
  }

  function wrote(): void {
    changed.value = true
    void queryClient.invalidateQueries({ queryKey: inventoryKeys.all })
    void refreshLookup()
  }

  function show(tone: Feedback['tone'], title: string, text: string | null = null, action?: Feedback['action']): void {
    feedback.value = { tone, title, text, ...(action ? { action } : {}) }
  }

  function showRefusal(code: string, ctx: RefusalContext = {}, fallback?: string, action?: Feedback['action']): void {
    const refusal = refusalText(code, ctx, fallback)
    // Without a title the text is the headline of the feedback
    show('danger', refusal.title ?? refusal.text, refusal.title ? refusal.text : null, action)
  }

  function back(): void {
    panel.value = { kind: 'scan' }
    fieldError.value = null
  }

  /** §12.2 step 3 on: what the label is now decides the panel. */
  function route(info: LabelInfo): Promise<void> | void {
    const refusal = info.use_refusal
    if (refusal === 'LABEL_LOT_EXPIRED') {
      showRefusal(refusal, {}, undefined, { kind: 'discard', info })
      return
    }
    if (refusal === 'LABEL_ALREADY_USED' && info.uses[0]) {
      panel.value = { kind: 'return', info, use: info.uses[0] }
      return
    }
    if (refusal) {
      showRefusal(refusal, { lotStatus: info.lot_status })
      return
    }
    if (info.needs_quantity) {
      fieldError.value = null
      panel.value = { kind: 'whole', info, tab: 'take' }
      return
    }
    return write(info)
  }

  /** A label by what its QR carries, or chosen in "Digitar código". */
  async function read(lotId: string, portionNumber: number): Promise<void> {
    if (busy.value) return
    const same = entries.value.find((entry) => !entry.whole && entry.use.lot.id === lotId && entry.use.portion_number === portionNumber)
    if (same && !correction.value) {
      show('warning', 'Já lida agora', `${same.use.portion_label} de ${same.itemName}. Nada mudou.`, { kind: 'undo', entry: same })
      return
    }
    pending.value = true
    try {
      const info = await inventoryService.getLabel(lotId, portionNumber)
      await route(info)
    } catch (error) {
      const apiError = toApiError(error)
      showRefusal(apiError.code, {}, apiError.message)
    } finally {
      pending.value = false
    }
  }

  /** A text that is not a lot link of the RistoApp (B01). */
  function unknownQr(): void {
    showRefusal('QR_UNKNOWN')
  }

  /** "Devolver" of Minhas movimentações: the row has the lot code and the portion label. */
  async function readByLabel(lotCode: string, portionLabel: string): Promise<void> {
    pending.value = true
    let lot: LotByCode
    try {
      lot = await inventoryService.getLotByCode(lotCode)
    } catch (error) {
      const apiError = toApiError(error)
      showRefusal(apiError.code, {}, apiError.message)
      return
    } finally {
      pending.value = false
    }
    const portion = lot.portions.find((candidate) => candidate.label === portionLabel)
    if (!portion) {
      showRefusal('LOT_NOT_FOUND')
      return
    }
    await read(lot.id, portion.number)
  }

  /** "Digitar código" (A04): the lot and its portions. */
  async function findLot(code: string): Promise<void> {
    pending.value = true
    try {
      lookup.value = { lot: await inventoryService.getLotByCode(code), error: null }
    } catch (error) {
      const apiError = toApiError(error)
      lookup.value = { lot: null, error: refusalText(apiError.code, {}, apiError.message).text }
    } finally {
      pending.value = false
    }
  }

  /** The typed lot again after a write: the grid shows the portion as used (Production 21 Revisão 5).
   * Never a whole lot: the lookup reads its label as soon as the lot arrives. */
  async function refreshLookup(): Promise<void> {
    const lot = lookup.value.lot
    if (lot?.portioning !== 'portions') return
    try {
      const fresh = await inventoryService.getLotByCode(lot.code)
      if (lookup.value.lot?.id === lot.id) lookup.value = { lot: fresh, error: null }
    } catch {
      // The grid stays as it was: the next reading answers with the refusal
    }
  }

  async function write(info: LabelInfo, quantity?: string): Promise<void> {
    const correcting = correction.value
    const payload = {
      lot_id: info.lot.id,
      portion_number: info.portion_number,
      ...(quantity ? { quantity } : {}),
      ...(correcting ? { corrects_use_id: correcting.useId } : {}),
    }
    pending.value = true
    fieldError.value = null
    try {
      const use = order.value
        ? await inventoryService.useLabelInOrder(order.value.id, payload)
        : await inventoryService.useLabel(payload)
      correction.value = null
      const whole = info.portioning === 'whole'
      entries.value.unshift({ key: next++, use, itemName: info.item.name, whole, leftover: null })
      if (whole) show('success', `Saiu do estoque: ${formatQuantity(use.quantity, use.unit)}`, `${info.item.name} · lote ${info.lot.code}`)
      else show('success', `Saiu do estoque: ${use.portion_label}`, `${info.item.name} · ${formatQuantity(use.quantity, use.unit)} · lote ${info.lot.code}`)
      panel.value = { kind: 'scan' }
      wrote()
    } catch (error) {
      const apiError = toApiError(error)
      if (apiError.code === 'LABEL_ALREADY_USED') {
        // Someone read it between the GET and the POST (§12.3): what the label is now decides
        pending.value = false
        await read(info.lot.id, info.portion_number)
        return
      }
      const failure = toLabelError(error, { lotStatus: info.lot_status, unit: info.item.unit })
      if (failure.field === 'quantity') fieldError.value = failure.text
      else if (failure.code === 'LABEL_LOT_EXPIRED') showRefusal(failure.code, {}, undefined, { kind: 'discard', info })
      else show('danger', failure.title ?? failure.text, failure.title ? failure.text : null)
    } finally {
      pending.value = false
    }
  }

  /** Whole lot, "Tirar" (A07). */
  async function take(quantity: string | null): Promise<void> {
    const current = panel.value
    if (current.kind !== 'whole' || busy.value) return
    if (!quantity || compareDecimal(quantity, '0') <= 0) {
      fieldError.value = refusalText('LABEL_QUANTITY_REQUIRED').text
      return
    }
    await write(current.info, quantity)
  }

  function replaceEntry(use: LabelUse): void {
    const index = entries.value.findIndex((entry) => entry.use.id === use.id)
    if (index < 0) return
    if (compareDecimal(use.remaining_quantity, '0') <= 0) entries.value.splice(index, 1)
    else entries.value[index] = { ...entries.value[index]!, use }
  }

  /** "Devolver ao estoque" (A06) and "Devolver" of a whole lot (A08). */
  async function giveBack(use: LabelUse, quantity?: string | null): Promise<void> {
    if (busy.value) return
    const current = panel.value
    const info = current.kind === 'whole' || current.kind === 'return' ? current.info : null
    const whole = info?.portioning === 'whole'
    if (whole && (!quantity || compareDecimal(quantity, '0') <= 0)) {
      fieldError.value = refusalText('LABEL_QUANTITY_REQUIRED').text
      return
    }
    pending.value = true
    fieldError.value = null
    try {
      const result = await inventoryService.returnLabel(use.id, whole && quantity ? { quantity } : {})
      replaceEntry(result.use)
      wrote()
      if (result.corrected_lot) {
        panel.value = { kind: 'returned', use: result.use, correctedLot: result.corrected_lot }
        feedback.value = null
        return
      }
      panel.value = { kind: 'scan' }
      show('success', `Voltou ao estoque: ${whole && quantity ? formatQuantity(quantity, use.unit) : use.portion_label}`)
    } catch (error) {
      const failure = toLabelError(error, {
        returns: use.returns,
        lotStatus: info?.lot_status,
        remaining: use.remaining_quantity,
        unit: use.unit,
      })
      if (failure.field === 'quantity') fieldError.value = failure.text
      else show('danger', failure.title ?? failure.text, failure.title ? failure.text : null)
    } finally {
      pending.value = false
    }
  }

  /** "Desfazer" (§12.5): the reading goes back, the row leaves the list. */
  async function undo(entry: ReadEntry): Promise<void> {
    if (busy.value) return
    pending.value = true
    try {
      await inventoryService.returnLabel(entry.use.id, entry.whole ? { quantity: entry.use.remaining_quantity } : {})
      entries.value = entries.value.filter((candidate) => candidate.key !== entry.key)
      show('success', `Leitura desfeita: ${entry.use.portion_label} voltou ao estoque.`)
      wrote()
    } catch (error) {
      const failure = toLabelError(error, { returns: entry.use.returns, remaining: entry.use.remaining_quantity, unit: entry.use.unit })
      show('danger', failure.title ?? failure.text, failure.title ? failure.text : null)
    } finally {
      pending.value = false
    }
  }

  function openLeftover(entry: ReadEntry): void {
    fieldError.value = null
    panel.value = { kind: 'leftover', entry }
  }

  /** "Etiquetar sobra" (A09, §12.6): smaller than the label, once per reading. */
  async function leftover(entry: ReadEntry, quantity: string | null): Promise<void> {
    if (busy.value) return
    const limit = entry.use.quantity
    if (!quantity || compareDecimal(quantity, '0') <= 0 || compareDecimal(quantity, limit) >= 0) {
      fieldError.value = leftoverLimitText(limit, entry.use.unit)
      return
    }
    pending.value = true
    fieldError.value = null
    try {
      const result = await inventoryService.labelLeftover(entry.use.id, { quantity })
      const index = entries.value.findIndex((candidate) => candidate.key === entry.key)
      if (index >= 0) entries.value[index] = { ...entry, use: result.use, leftover: quantity }
      panel.value = { kind: 'scan' }
      show('success', `Sobra etiquetada: ${formatQuantity(quantity, entry.use.unit)}`, `Imprima a etiqueta nova no lote ${entry.use.lot.code}.`, {
        kind: 'lot',
        lotId: entry.use.lot.id,
      })
      wrote()
    } catch (error) {
      const failure = toLabelError(error, { labelQuantity: limit, unit: entry.use.unit })
      if (failure.field === 'quantity') fieldError.value = failure.text
      else show('danger', failure.title ?? failure.text, failure.title ? failure.text : null)
    } finally {
      pending.value = false
    }
  }

  function openDiscard(info: LabelInfo): void {
    panel.value = { kind: 'discard', info }
  }

  /** "Descartar lote" of an expired lot (A14): the loss "Validade vencida" of the whole balance. */
  async function discard(): Promise<void> {
    const current = panel.value
    if (current.kind !== 'discard' || busy.value) return
    const error = await discarding.discard(current.info.lot.id)
    panel.value = { kind: 'scan' }
    if (error) {
      show('danger', error)
      return
    }
    changed.value = true
    show('success', `Lote ${current.info.lot.code} descartado. A perda foi lançada com o motivo "Validade vencida".`)
  }

  /** "Ler a etiqueta certa" (A13): the next reading goes with corrects_use_id. */
  function startCorrection(): void {
    const current = panel.value
    if (current.kind !== 'returned') return
    correction.value = { useId: current.use.id, orderCode: current.use.reference?.code ?? '' }
    panel.value = { kind: 'scan' }
    feedback.value = null
  }

  return {
    panel,
    feedback,
    entries,
    changed,
    fieldError,
    order,
    correction,
    lookup,
    busy,
    reset,
    back,
    read,
    readByLabel,
    unknownQr,
    findLot,
    take,
    giveBack,
    undo,
    openLeftover,
    leftover,
    openDiscard,
    discard,
    startCorrection,
  }
}
