// The state and the writes of the "Ler etiqueta" dialog of the app (Inventory 41 §10.3 and §12):
// a reading is a total take, written at once (Inventory 41, decision 151). No quantity, no return,
// no leftover and no undo here: the admin reverses a reading on the lot (Production 23).
import { useQueryClient } from '@tanstack/vue-query'
import { computed, ref, shallowRef } from 'vue'

import { toApiError } from '@/shared/api/errors'
import type { LabelReadingRequest } from '@/shared/composables/useLabelReading'

import { inventoryKeys } from '../constants'
import { refusalText, toLabelError, type RefusalContext } from '../label-reading'
import { inventoryService } from '../service'
import type { LabelInfo, LabelUse, LotByCode } from '../types'
import { formatQuantity } from '../utils'

/** The justification rule of the discard (decision 163, Inventory 41 §11). */
export const DISCARD_JUSTIFICATION_MIN = 10
export const DISCARD_JUSTIFICATION_HINT = 'Escreva ao menos 10 caracteres.'

/** A reading of this session: "Lidas agora". */
export interface ReadEntry {
  key: number
  use: LabelUse
  itemName: string
  /** A whole lot ("pote"): the lot is empty after the reading. */
  whole: boolean
}

export type Panel = { kind: 'scan' } | { kind: 'discard'; info: LabelInfo }

export interface Feedback {
  tone: 'success' | 'warning' | 'danger'
  title: string
  text: string | null
  action?: { kind: 'discard'; info: LabelInfo }
}

export function useLabelReading() {
  const queryClient = useQueryClient()

  const panel = shallowRef<Panel>({ kind: 'scan' })
  const feedback = shallowRef<Feedback | null>(null)
  const entries = ref<ReadEntry[]>([])
  const pending = ref(false)
  const changed = ref(false)
  /** The message under the field of the open panel (quantity is gone; the justification is left). */
  const fieldError = ref<string | null>(null)
  const order = shallowRef<{ id: string; code: string } | null>(null)
  const lookup = shallowRef<{ lot: LotByCode | null; error: string | null }>({ lot: null, error: null })
  let next = 0

  const busy = computed(() => pending.value)

  function reset(request: LabelReadingRequest | null = null): void {
    panel.value = { kind: 'scan' }
    feedback.value = null
    entries.value = []
    changed.value = false
    fieldError.value = null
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

  /** §12.2 step 3 on: what the label is now decides the reading (Inventory 41 §10.3: a used label is only refused). */
  function route(info: LabelInfo): Promise<void> | void {
    const refusal = info.use_refusal
    if (refusal === 'LABEL_LOT_EXPIRED') {
      showRefusal(refusal, {}, undefined, { kind: 'discard', info })
      return
    }
    if (refusal) {
      showRefusal(refusal, { lotStatus: info.lot_status })
      return
    }
    return write(info)
  }

  /** A label by what its QR carries, or chosen in "Digitar código". */
  async function read(lotId: string, portionNumber: number): Promise<void> {
    if (busy.value) return
    const same = entries.value.find((entry) => !entry.whole && entry.use.lot.id === lotId && entry.use.portion_number === portionNumber)
    if (same) {
      show('warning', 'Já lida agora', `${same.use.portion_label} de ${same.itemName}. Nada mudou.`)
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

  /** Writes the reading: a total take, with no quantity (Inventory 41, decision 151). */
  async function write(info: LabelInfo): Promise<void> {
    const payload = { lot_id: info.lot.id, portion_number: info.portion_number }
    pending.value = true
    fieldError.value = null
    try {
      const use = order.value
        ? await inventoryService.useLabelInOrder(order.value.id, payload)
        : await inventoryService.useLabel(payload)
      const whole = info.portioning === 'whole'
      entries.value.unshift({ key: next++, use, itemName: info.item.name, whole })
      if (whole) show('success', 'Pote baixado: o lote acabou.', `${info.item.name} · ${formatQuantity(use.quantity, use.unit)} · lote ${info.lot.code}`)
      else show('success', 'Porção baixada.', `${info.item.name} · ${use.portion_label} · lote ${info.lot.code}`)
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
      if (failure.code === 'LABEL_LOT_EXPIRED') showRefusal(failure.code, {}, undefined, { kind: 'discard', info })
      else show('danger', failure.title ?? failure.text, failure.title ? failure.text : null)
    } finally {
      pending.value = false
    }
  }

  function openDiscard(info: LabelInfo): void {
    fieldError.value = null
    panel.value = { kind: 'discard', info }
  }

  /** "Descartar lote" of an expired lot, with the justification (Inventory 41 §9, decision 163). */
  async function discard(justification: string): Promise<void> {
    const current = panel.value
    if (current.kind !== 'discard' || busy.value) return
    if (justification.trim().length < DISCARD_JUSTIFICATION_MIN) {
      fieldError.value = DISCARD_JUSTIFICATION_HINT
      return
    }
    pending.value = true
    fieldError.value = null
    try {
      await inventoryService.discardExpiredLot(current.info.lot.id, justification.trim())
      panel.value = { kind: 'scan' }
      show('success', `Lote ${current.info.lot.code} descartado.`, 'A baixa ficou registrada com a justificativa.')
      wrote()
    } catch (error) {
      const apiError = toApiError(error)
      if (apiError.status === 422) fieldError.value = DISCARD_JUSTIFICATION_HINT
      else {
        panel.value = { kind: 'scan' }
        show('danger', apiError.message)
      }
    } finally {
      pending.value = false
    }
  }

  return {
    panel,
    feedback,
    entries,
    changed,
    fieldError,
    order,
    lookup,
    busy,
    reset,
    back,
    read,
    readByLabel,
    unknownQr,
    findLot,
    openDiscard,
    discard,
  }
}
