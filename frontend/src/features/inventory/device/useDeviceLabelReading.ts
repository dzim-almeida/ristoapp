// The state of the "Ler etiqueta" dialog of the shared device (Operational 10 §12): the readings
// build a list and nothing is written until the PIN; the whole list goes in one batch, all or
// nothing (revision 6 of the agreement). The PIN never goes into reactive state (§12.3 step 4).
import { useQueryClient } from '@tanstack/vue-query'
import { computed, ref, shallowRef } from 'vue'

import { toApiError, type ApiError } from '@/shared/api/errors'
import type { OperatorIdentity } from '@/shared/api/operators'
import type { LabelReadingRequest } from '@/shared/composables/useLabelReading'
import { useDeviceSound } from '@/shared/composables/useDeviceSound'
import { isPinError } from '@/shared/composables/usePinErrors'
import { compareDecimal } from '@/shared/utils/decimal'

import { leftoverLimitText, refusalText, remainingOf, type RefusalContext } from '../label-reading'
import type { LabelBatchResult, LabelInfo, LabelUse, LotByCode } from '../types'
import { formatQuantity } from '../utils'
import { LABEL_BATCH_MAX, batchSummary, entryLabel, labelCount, refusalIndex, toOperations, type DraftEntry } from './label-batch'
import { deviceInventoryService } from './service'

/** What the leftover panel shows: a reading of the list or an older reading (A09). */

export interface LeftoverTarget {
  /** The line of the list that takes the leftover; null for an older reading. */
  entryKey: string | null
  info: LabelInfo
  /** The older reading; null for a reading of the list. */
  use: LabelUse | null
  source: { itemName: string; use: Pick<LabelUse, 'unit' | 'quantity' | 'portion_label' | 'lot'> }
}

export type DevicePanel =
  | { kind: 'scan' }
  | { kind: 'whole'; info: LabelInfo; tab: 'take' | 'return' }
  | { kind: 'return'; info: LabelInfo; use: LabelUse }
  | { kind: 'leftover'; target: LeftoverTarget }
  | { kind: 'discard'; info: LabelInfo }

/** reading: step 1; identify: the PIN of the batch; discard: the PIN of a discard; result: A12, A13. */
export type DeviceStage = 'reading' | 'identify' | 'discard' | 'result'

export interface DeviceFeedback {
  tone: 'success' | 'warning' | 'danger'
  title: string
  text: string | null
  action?: { kind: 'discard'; info: LabelInfo } | { kind: 'remove'; key: string }
}

export interface BatchOutcome {
  operatorId: string
  /** "2 etiquetas saíram do estoque e 1 voltou." */
  summary: string
  results: LabelBatchResult[]
}

const NO_CONNECTION = refusalText('NETWORK_ERROR', { device: true })

export function useDeviceLabelReading() {
  const queryClient = useQueryClient()
  const sound = useDeviceSound()

  const stage = ref<DeviceStage>('reading')
  const panel = shallowRef<DevicePanel>({ kind: 'scan' })
  const feedback = shallowRef<DeviceFeedback | null>(null)
  const entries = ref<DraftEntry[]>([])
  const pending = ref(false)
  const saving = ref(false)
  const changed = ref(false)
  const fieldError = ref<string | null>(null)
  /** The refusal of the PIN of the last attempt, for the OperatorStep (A11). */
  const pinError = shallowRef<ApiError | null>(null)
  /** A refusal of the write that is neither of the PIN nor of a line ("Sem conexão."). */
  const saveError = shallowRef<{ title: string | null; text: string } | null>(null)
  const order = shallowRef<{ id: string; code: string; responsibleName: string | null } | null>(null)
  /** "Ler a etiqueta certa" (A13): the next reading goes with corrects_use_id. */
  const correction = shallowRef<{ useId: string; orderCode: string } | null>(null)
  const lookup = shallowRef<{ lot: LotByCode | null; error: string | null }>({ lot: null, error: null })
  const outcome = shallowRef<BatchOutcome | null>(null)
  /** A refusal that is not of the PIN clears the digits of the step: the dialog remounts it. */
  const stepKey = ref(0)
  let next = 0

  const busy = computed(() => pending.value || saving.value)
  const operationCount = computed(() => toOperations(entries.value).operations.length)
  const full = computed(() => operationCount.value >= LABEL_BATCH_MAX)
  const count = computed(() => labelCount(entries.value))
  /** Something to write: the refused lines stay out. */
  const canContinue = computed(() => entries.value.some((entry) => entry.kind !== 'refused'))

  function reset(request: LabelReadingRequest | null = null): void {
    stage.value = 'reading'
    panel.value = { kind: 'scan' }
    feedback.value = null
    entries.value = []
    changed.value = false
    fieldError.value = null
    pinError.value = null
    saveError.value = null
    correction.value = null
    lookup.value = { lot: null, error: null }
    outcome.value = null
    order.value =
      request && 'order' in request
        ? { id: request.order.id, code: request.order.code, responsibleName: request.order.responsibleName ?? null }
        : null
  }

  const key = () => `entry-${next++}`

  function show(tone: DeviceFeedback['tone'], title: string, text: string | null = null, action?: DeviceFeedback['action']): void {
    feedback.value = { tone, title, text, ...(action ? { action } : {}) }
  }

  /** A refusal of a reading: a "Recusada" line, the feedback and the refusal sound (B01). */
  function refuse(code: string, label: string, ctx: RefusalContext = {}, fallback?: string, action?: DeviceFeedback['action']): void {
    const refusal = refusalText(code, { ...ctx, device: true }, fallback)
    entries.value.unshift({ key: key(), kind: 'refused', title: refusal.title, text: refusal.text, label })
    show('danger', refusal.title ?? refusal.text, refusal.title ? refusal.text : null, action)
    sound.play('refused')
  }

  function fullWarning(): boolean {
    if (!full.value) return false
    show('warning', 'Grave estas leituras antes de ler mais. Cabem 50 por vez.')
    return true
  }

  function back(): void {
    panel.value = { kind: 'scan' }
    fieldError.value = null
  }

  function addUse(info: LabelInfo, quantity: string | null): void {
    const correcting = correction.value
    entries.value.unshift({ key: key(), kind: 'use', info, quantity, leftover: null, correctsUseId: correcting?.useId ?? null })
    correction.value = null
    panel.value = { kind: 'scan' }
    const amount = quantity ?? info.quantity
    const what = amount ? ` · ${formatQuantity(amount, info.item.unit)}` : ''
    show('success', `Lida: ${info.portioning === 'whole' ? 'Lote inteiro' : info.portion_label}`, `${info.item.name}${what} · lote ${info.lot.code}`)
  }

  /** What the label is now decides the line or the panel (Inventory 32 §12.2, without writing). */
  function route(info: LabelInfo): void {
    const refusal = info.use_refusal
    if (refusal === 'LABEL_LOT_EXPIRED') {
      refuse(refusal, entryLabel(info), {}, undefined, { kind: 'discard', info })
      return
    }
    if (refusal === 'LABEL_ALREADY_USED' && info.uses[0]) {
      sound.play('ok')
      panel.value = { kind: 'return', info, use: info.uses[0] }
      return
    }
    if (refusal) {
      refuse(refusal, entryLabel(info), { lotStatus: info.lot_status })
      return
    }
    sound.play('ok')
    if (info.portioning === 'whole') {
      fieldError.value = null
      panel.value = { kind: 'whole', info, tab: 'take' }
      return
    }
    addUse(info, null)
  }

  /** A label by what its QR carries, or chosen in "Digitar código". */
  async function read(lotId: string, portionNumber: number): Promise<void> {
    if (busy.value || fullWarning()) return
    const same = entries.value.find(
      (entry) => entry.kind === 'use' && entry.info.portioning !== 'whole' && entry.info.lot.id === lotId && entry.info.portion_number === portionNumber,
    )
    if (same && same.kind === 'use' && !correction.value) {
      show('warning', 'Já lida agora', `${same.info.portion_label} de ${same.info.item.name}. Nada mudou.`, { kind: 'remove', key: same.key })
      return
    }
    pending.value = true
    try {
      route(await deviceInventoryService.getLabel(lotId, portionNumber))
    } catch (error) {
      const apiError = toApiError(error)
      refuse(apiError.code, `Porção ${portionNumber}`, {}, apiError.message)
    } finally {
      pending.value = false
    }
  }

  /** A text that is not a lot link of the RistoApp (B01). */
  function unknownQr(): void {
    const refusal = refusalText('QR_UNKNOWN')
    show('danger', refusal.title ?? refusal.text, refusal.title ? refusal.text : null)
    sound.play('refused')
  }

  /** "Devolver" of the Movimentações: the row has the lot code and the portion label. */
  async function readByLabel(lotCode: string, portionLabel: string): Promise<void> {
    pending.value = true
    let lot: LotByCode
    try {
      lot = await deviceInventoryService.getLotByCode(lotCode)
    } catch (error) {
      const apiError = toApiError(error)
      refuse(apiError.code, `Lote ${lotCode}`, {}, apiError.message)
      return
    } finally {
      pending.value = false
    }
    const portion = lot.portions.find((candidate) => candidate.label === portionLabel)
    if (!portion) {
      refuse('LOT_NOT_FOUND', `Lote ${lotCode}`)
      return
    }
    await read(lot.id, portion.number)
  }

  /** "Digitar código" (A04): the lot and its portions. */
  async function findLot(code: string): Promise<void> {
    pending.value = true
    try {
      lookup.value = { lot: await deviceInventoryService.getLotByCode(code), error: null }
    } catch (error) {
      const apiError = toApiError(error)
      lookup.value = { lot: null, error: refusalText(apiError.code, { device: true }, apiError.message).text }
    } finally {
      pending.value = false
    }
  }

  const positive = (quantity: string | null): quantity is string => quantity !== null && compareDecimal(quantity, '0') > 0

  /** Whole lot, "Incluir {q}" (A07). */
  function take(quantity: string | null): void {
    const current = panel.value
    if (current.kind !== 'whole' || busy.value) return
    if (!positive(quantity)) {
      fieldError.value = refusalText('LABEL_QUANTITY_REQUIRED').text
      return
    }
    fieldError.value = null
    addUse(current.info, quantity)
  }

  /** "Incluir a devolução" (A06) and the return of a whole lot (A08). */
  function giveBack(use: LabelUse, quantity: string | null = null): void {
    const current = panel.value
    if ((current.kind !== 'whole' && current.kind !== 'return') || busy.value || fullWarning()) return
    const whole = current.info.portioning === 'whole'
    if (whole && !positive(quantity)) {
      fieldError.value = refusalText('LABEL_QUANTITY_REQUIRED').text
      return
    }
    if (whole && quantity && compareDecimal(quantity, remainingOf(use)) > 0) {
      fieldError.value = refusalText('LABEL_RETURN_EXCEEDS_USE', { remaining: remainingOf(use), unit: use.unit }).text
      return
    }
    fieldError.value = null
    // One return per reading in the list: a second one replaces it
    entries.value = entries.value.filter((entry) => !(entry.kind === 'return' && entry.use.id === use.id))
    entries.value.unshift({ key: key(), kind: 'return', info: current.info, use, quantity: whole ? quantity : null })
    panel.value = { kind: 'scan' }
    show('success', `Devolver: ${whole && quantity ? formatQuantity(quantity, use.unit) : use.portion_label}`, `${current.info.item.name} · lote ${current.info.lot.code}`)
  }

  /** "Sobra" of a reading of the list (A03): portioned and without a leftover yet. */
  function openLeftover(entryKey: string): void {
    const entry = entries.value.find((candidate) => candidate.key === entryKey)
    if (entry?.kind !== 'use' || !entry.info.quantity) return
    const { info } = entry
    fieldError.value = null
    panel.value = {
      kind: 'leftover',
      target: {
        entryKey,
        info,
        use: null,
        source: { itemName: info.item.name, use: { unit: info.item.unit, quantity: info.quantity!, portion_label: info.portion_label, lot: info.lot } },
      },
    }
  }

  /** "Etiquetar sobra" of an older reading (A06): it becomes a line of its own. */
  function openOldLeftover(use: LabelUse): void {
    const current = panel.value
    if (current.kind !== 'return') return
    fieldError.value = null
    panel.value = { kind: 'leftover', target: { entryKey: null, info: current.info, use, source: { itemName: current.info.item.name, use } } }
  }

  /** "Incluir a sobra de {q}" (A09): smaller than the label, once per reading (§12.1). */
  function leftover(quantity: string | null): void {
    const current = panel.value
    if (current.kind !== 'leftover' || busy.value) return
    const { target } = current
    const limit = target.source.use.quantity
    if (!positive(quantity) || compareDecimal(quantity, limit) >= 0) {
      fieldError.value = leftoverLimitText(limit, target.source.use.unit)
      return
    }
    if (fullWarning()) return
    fieldError.value = null
    if (target.entryKey) {
      entries.value = entries.value.map((entry) => (entry.key === target.entryKey && entry.kind === 'use' ? { ...entry, leftover: quantity } : entry))
    } else if (target.use) {
      const use = target.use
      entries.value = entries.value.filter((entry) => !(entry.kind === 'leftover' && entry.use.id === use.id))
      entries.value.unshift({ key: key(), kind: 'leftover', info: target.info, use, quantity })
    }
    panel.value = { kind: 'scan' }
    show('success', `Sobra de ${formatQuantity(quantity, target.source.use.unit)} incluída`, `${target.source.itemName} · ${target.source.use.portion_label}`)
  }

  /** Remove a line: nothing of it was written. */
  function remove(entryKey: string): void {
    entries.value = entries.value.filter((entry) => entry.key !== entryKey)
    if (feedback.value?.action?.kind === 'remove' && feedback.value.action.key === entryKey) feedback.value = null
  }

  function openDiscard(info: LabelInfo): void {
    panel.value = { kind: 'discard', info }
  }

  /** "Descartar lote" (A14): asks for the PIN now; the discard is not an operation of the batch (D8). */
  function askDiscard(): void {
    if (panel.value.kind !== 'discard') return
    pinError.value = null
    saveError.value = null
    stage.value = 'discard'
  }

  async function discard(identity: OperatorIdentity): Promise<void> {
    const current = panel.value
    if (current.kind !== 'discard' || saving.value) return
    saving.value = true
    pinError.value = null
    saveError.value = null
    try {
      await deviceInventoryService.discardLot(current.info.lot.id, identity)
      changed.value = true
      void queryClient.invalidateQueries({ queryKey: ['device'] })
      stage.value = 'reading'
      panel.value = { kind: 'scan' }
      show('success', `Lote ${current.info.lot.code} descartado. A perda foi lançada com o motivo "Validade vencida".`)
    } catch (error) {
      const apiError = toApiError(error)
      if (isPinError(apiError)) pinError.value = apiError
      else {
        saveError.value = apiError.code === 'NETWORK_ERROR' ? NO_CONNECTION : { title: null, text: apiError.message }
        stepKey.value += 1
      }
    } finally {
      saving.value = false
    }
  }

  /** "Continuar · {n} etiquetas": step 2, who confirms with the PIN. */
  function toIdentify(): void {
    if (!canContinue.value || busy.value) return
    pinError.value = null
    saveError.value = null
    stage.value = 'identify'
  }

  /** "Voltar": the list of step 1 is kept (A10). */
  function backToReading(): void {
    if (saving.value) return
    stage.value = 'reading'
    saveError.value = null
  }

  /** §12.3: the PIN lives only in this call. */
  async function save(identity: OperatorIdentity): Promise<void> {
    if (saving.value || stage.value !== 'identify') return
    const { operations, keys } = toOperations(entries.value)
    if (operations.length === 0 || !identity.pin) return
    saving.value = true
    pinError.value = null
    saveError.value = null
    try {
      const batch = await deviceInventoryService.labelBatch({
        operator_id: identity.operator_id,
        pin: identity.pin,
        ...(order.value ? { order_id: order.value.id } : {}),
        operations,
      })
      changed.value = true
      outcome.value = { operatorId: identity.operator_id, summary: batchSummary(entries.value, 'past'), results: batch.results }
      entries.value = []
      feedback.value = null
      stage.value = 'result'
      void queryClient.invalidateQueries({ queryKey: ['device'] })
    } catch (error) {
      const apiError = toApiError(error)
      if (isPinError(apiError)) {
        pinError.value = apiError
        return
      }
      const index = refusalIndex(apiError)
      const entryKey = index === null ? undefined : keys[index]
      if (entryKey !== undefined) {
        markRefused(entryKey, apiError)
        stage.value = 'reading'
        panel.value = { kind: 'scan' }
        sound.play('refused')
        show('danger', 'Nada foi gravado.', 'Remova a etiqueta recusada e continue.')
        return
      }
      saveError.value = apiError.code === 'NETWORK_ERROR' ? NO_CONNECTION : { title: 'Nada foi gravado.', text: apiError.message }
      stepKey.value += 1
    } finally {
      saving.value = false
    }
  }

  /** The line of the refused operation becomes "Recusada", with the message of the API (§9). */
  function markRefused(entryKey: string, error: ApiError): void {
    entries.value = entries.value.map((entry) => {
      if (entry.key !== entryKey || entry.kind === 'refused') return entry
      const use = entry.kind === 'use' ? null : entry.use
      const refusal = refusalText(
        error.code,
        { device: true, returns: use?.returns, remaining: use ? remainingOf(use) : undefined, unit: entry.info.item.unit, labelQuantity: entry.info.quantity },
        error.message,
      )
      return { key: entry.key, kind: 'refused', title: refusal.title, text: refusal.text, label: entryLabel(entry.info) }
    })
  }

  /** "Ler a etiqueta certa" (A13): back to step 1 with an empty list. */
  function startCorrection(result: LabelBatchResult): void {
    correction.value = { useId: result.use.id, orderCode: result.use.reference?.code ?? '' }
    entries.value = []
    outcome.value = null
    feedback.value = null
    panel.value = { kind: 'scan' }
    stage.value = 'reading'
  }

  return {
    stage,
    panel,
    feedback,
    entries,
    changed,
    fieldError,
    pinError,
    saveError,
    order,
    correction,
    lookup,
    outcome,
    stepKey,
    busy,
    saving,
    full,
    count,
    canContinue,
    reset,
    back,
    read,
    readByLabel,
    unknownQr,
    findLot,
    take,
    giveBack,
    openLeftover,
    openOldLeftover,
    leftover,
    remove,
    openDiscard,
    askDiscard,
    discard,
    toIdentify,
    backToReading,
    save,
    startCorrection,
    summary: computed(() => batchSummary(entries.value, 'present')),
  }
}
