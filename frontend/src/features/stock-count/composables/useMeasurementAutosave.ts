import { onScopeDispose, ref, watch, type Ref } from 'vue'

import { toApiError } from '@/shared/api/errors'

import { AUTOSAVE_DEBOUNCE_MS } from '../constants'
import { toMeasurementsBody, type MeasurementRowValues } from '../schemas/measurement-form.schema'
import { stockCountService } from '../service'
import type { ExecutionItem, SaveState } from '../types'
import type { SaveTracker } from './useSaveTracker'

/** The rows of a saved item; one blank row in its display unit when it has none. */
export function rowsOf(item: ExecutionItem): MeasurementRowValues[] {
  if (item.measurements.length === 0) return [{ quantity: null, unit: item.item.unit, packageId: null }]
  return [...item.measurements]
    .sort((a, b) => a.position - b.position)
    .map((part) => ({ quantity: part.quantity, unit: part.package ? null : part.unit, packageId: part.package?.id ?? null }))
}

export interface AutosaveOptions {
  /** The answer of the server (or the item read again): the screen puts it in the cache. */
  onSaved: (item: ExecutionItem) => void
  /** NOT_RESPONSIBLE, CARD_NOT_YOURS or EXECUTION_STATUS_INVALID: the screen reads the execution again. */
  onExecutionChanged: () => void
  tracker?: SaveTracker | null
}

/** A failure that a new try may solve: no answer, or one that says nothing of the measurement. */
export const NETWORK_MESSAGE = 'Não foi possível salvar esta medição. Verifique a conexão.'

/**
 * The autosave of one item (§9.5, D1 to D3): 600 ms after the last change, only with every row
 * filled; one write in flight at a time, the next with the version of the previous answer.
 */
export function useMeasurementAutosave(executionId: Ref<string>, item: Ref<ExecutionItem>, options: AutosaveOptions) {
  const rows = ref<MeasurementRowValues[]>(rowsOf(item.value))
  const state = ref<SaveState>('idle')
  /** MEASUREMENT_INVALID per row: the field of the API is measurements.N.*. */
  const rowErrors = ref<Record<number, string>>({})
  const message = ref<string | null>(null)
  /** ITEM_VERSION_CONFLICT: the item as it is now, shown after "Entendi". */
  const current = ref<ExecutionItem | null>(null)
  /** The time of the last answer of this item. */
  const savedAt = ref<string | null>(null)
  /** ITEM_MOVED_WHILE_MEASURING: the stock moved after the marker; "Medir de novo" (Stock-Count 19). */
  const moved = ref(false)
  /** "Medir de novo" of an item that is not semi-prepared: the next measurement goes with `restart`. */
  const restarting = ref(false)

  let version = item.value.version
  let timer: ReturnType<typeof setTimeout> | null = null
  let inFlight = false
  let queued = false

  const report = (at?: string | null) => {
    if (at) savedAt.value = at
    options.tracker?.report(item.value.id, state.value, at)
  }
  function setState(next: SaveState, at?: string | null): void {
    state.value = next
    report(at)
  }
  report()

  // A newer item from outside (the cache after a reload) replaces untouched rows
  watch(item, (next) => {
    if ((state.value === 'idle' || state.value === 'saved') && !inFlight && next.version >= version) {
      version = next.version
      rows.value = rowsOf(next)
    }
  })

  function clearTimer(): void {
    if (timer) clearTimeout(timer)
    timer = null
  }

  /** A change of the rows: the send waits 600 ms, and only a complete set is sent (D2). */
  function edit(next: MeasurementRowValues[]): void {
    rows.value = next
    rowErrors.value = {}
    message.value = null
    moved.value = false
    setState('dirty')
    clearTimer()
    if (toMeasurementsBody(version, next)) timer = setTimeout(() => void flush(), AUTOSAVE_DEBOUNCE_MS)
  }

  async function reread(): Promise<ExecutionItem | null> {
    try {
      const fresh = await stockCountService.getExecutionItem(executionId.value, item.value.id)
      options.onSaved(fresh)
      return fresh
    } catch {
      return null
    }
  }

  async function flush(): Promise<void> {
    clearTimer()
    if (inFlight) {
      queued = true
      return
    }
    const body = toMeasurementsBody(version, rows.value)
    if (!body) return setState('dirty')
    if (restarting.value) body.restart = true
    const sent = JSON.stringify(rows.value)
    inFlight = true
    message.value = null
    setState('saving')
    try {
      const saved = await stockCountService.saveMeasurements(executionId.value, item.value.id, body)
      inFlight = false
      version = saved.version
      restarting.value = false
      options.onSaved(saved)
      const changed = queued || JSON.stringify(rows.value) !== sent
      queued = false
      if (!changed) return setState('saved', new Date().toISOString())
      // Edited while the write was in flight: the next one goes now, with the new version (D1)
      report(new Date().toISOString())
      if (toMeasurementsBody(version, rows.value)) return flush()
      return setState('dirty')
    } catch (error) {
      inFlight = false
      queued = false
      const apiError = toApiError(error)
      switch (apiError.code) {
        case 'ITEM_MOVED_WHILE_MEASURING':
          moved.value = true
          return setState('idle')
        case 'ITEM_VERSION_CONFLICT':
          // D3: the local edit goes; the current value comes back after "Entendi"
          setState('conflict')
          current.value = await reread()
          return
        case 'MEASUREMENT_INVALID': {
          const errors: Record<number, string> = {}
          for (const [field, text] of Object.entries(apiError.fields)) {
            const index = /^measurements\.(\d+)\./.exec(field)?.[1]
            if (index !== undefined) errors[Number(index)] = text
          }
          rowErrors.value = errors
          message.value = Object.keys(errors).length > 0 ? null : apiError.message
          return setState('error')
        }
        case 'ITEM_EXCLUDED':
        case 'ITEM_NOT_EDITABLE': {
          message.value = apiError.code === 'ITEM_EXCLUDED' ? 'Este item foi excluído da contagem.' : 'Este item já foi enviado. Só os itens em recontagem podem ser alterados.'
          const fresh = await reread()
          if (fresh) {
            version = fresh.version
            rows.value = rowsOf(fresh)
          }
          return setState('idle')
        }
        case 'NOT_RESPONSIBLE':
        // The card belongs to someone else (Stock-Count 50 §4.1, 56 §8.8): the same way out, with the server text
        case 'CARD_NOT_YOURS':
        case 'EXECUTION_STATUS_INVALID':
          message.value = apiError.message
          setState('error')
          options.onExecutionChanged()
          return
        default:
          message.value = NETWORK_MESSAGE
          return setState('error')
      }
    }
  }

  /**
   * A save without parts, only for a semi-prepared item: "Não há etiquetas" concludes it (Stock-Count 15
   * D1); with `restart`, "Medir de novo" drops the parts and the marker (Stock-Count 19 §7).
   */
  async function sendEmpty(restart: boolean): Promise<void> {
    clearTimer()
    if (inFlight) return
    inFlight = true
    message.value = null
    setState('saving')
    try {
      const body = restart ? { version, measurements: [], restart: true } : { version, measurements: [] }
      const saved = await stockCountService.saveMeasurements(executionId.value, item.value.id, body)
      inFlight = false
      version = saved.version
      moved.value = false
      rows.value = rowsOf(saved)
      options.onSaved(saved)
      setState('saved', new Date().toISOString())
    } catch (error) {
      inFlight = false
      const apiError = toApiError(error)
      if (apiError.code === 'ITEM_VERSION_CONFLICT') {
        setState('conflict')
        current.value = await reread()
        return
      }
      message.value = apiError.status === 0 ? NETWORK_MESSAGE : apiError.message
      setState('error')
    }
  }
  /**
   * "Medir de novo" after ITEM_MOVED_WHILE_MEASURING. The API takes a restart with no part only for a semi-prepared
   * item; any other goes blank here and restarts with its next measurement (Stock-Count 70 §6.6).
   */
  async function restart(): Promise<void> {
    if (item.value.item.kind === 'semi_prepared') return sendEmpty(true)
    clearTimer()
    moved.value = false
    message.value = null
    restarting.value = true
    rows.value = [{ quantity: null, unit: item.value.item.unit, packageId: null }]
    setState('dirty')
  }
  const noLabels = () => sendEmpty(false)

  /** "Tentar novamente": sends what is on the screen. */
  const retry = () => flush()

  /** "Entendi": the value of the server replaces the local one. */
  function acknowledge(): void {
    const fresh = current.value ?? item.value
    version = fresh.version
    rows.value = rowsOf(fresh)
    current.value = null
    restarting.value = false
    setState('idle')
  }

  // Leaving the card (another tab or page) with a send waiting: it goes now instead of being lost
  onScopeDispose(() => {
    const id = item.value.id
    if (timer) void flush().finally(() => options.tracker?.remove(id))
    else options.tracker?.remove(id)
  })

  return { rows, state, rowErrors, message, savedAt, moved, restarting, edit, retry, acknowledge, restart, noLabels }
}
