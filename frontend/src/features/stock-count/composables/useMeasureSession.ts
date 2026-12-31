import { useEventListener } from '@vueuse/core'
import { computed, effectScope, onScopeDispose, ref, shallowReactive, watch, type EffectScope, type Ref } from 'vue'

import { MEASUREMENTS_MAX } from '../constants'
import type { MeasurementRowValues } from '../schemas/measurement-form.schema'
import type { ExecutionItem } from '../types'
import { adjustTyped, fromQuantity, inexactMessage, pressKey, quickStep, takesDecimals, toQuantity, type KeypadKey } from '../utils'
import { NETWORK_MESSAGE, useMeasurementAutosave } from './useMeasurementAutosave'
import type { SaveTracker } from './useSaveTracker'

/** One part as typed: the text has the comma of the pad; blank is not a measurement. */
export interface TypedPart {
  text: string
  unit: MeasurementRowValues['unit']
  packageId: string | null
}

/** Why an item needs the person again (§6.3). */
export type MeasureProblem = 'error' | 'conflict' | 'moved' | 'notice'

interface Slot {
  scope: EffectScope
  autosave: ReturnType<typeof useMeasurementAutosave>
  parts: Ref<TypedPart[]>
  active: Ref<number>
  /** The parts are a draft of this phone; without it they follow what is saved. */
  touched: Ref<boolean>
  /** The next digit replaces the value on screen, which was there before. */
  replace: Ref<boolean>
  /** The last send had no part ("Não há etiquetas"): a new try sends the same. */
  sentEmpty: boolean
}

export interface MeasureSessionOptions {
  /** A function, not an event: an answer may come after the screen is gone. */
  onSaved: (item: ExecutionItem) => void
  onExecutionChanged: () => void
  tracker?: SaveTracker | null
}

const toPart = (row: MeasurementRowValues): TypedPart => ({ text: fromQuantity(row.quantity), unit: row.unit, packageId: row.packageId })
const toRow = (part: TypedPart): MeasurementRowValues => ({ quantity: toQuantity(part.text), unit: part.unit, packageId: part.packageId })
const filled = (parts: TypedPart[]) => parts.filter((part) => part.text !== '')

/**
 * The measure mode of one group (Stock-Count 70 §6.3 and §6.4): which item is on screen, what is being typed and one
 * autosave per visited item, alive until the mode closes, so that "Próximo item" never waits and a failure is not lost.
 */
export function useMeasureSession(executionId: Ref<string>, source: Ref<ExecutionItem[]>, options: MeasureSessionOptions) {
  const slots = shallowReactive(new Map<string, Slot>())
  /** The answers of the saves, ahead of the list read before them. */
  const answers = shallowReactive(new Map<string, ExecutionItem>())
  const items = computed(() =>
    source.value.map((item) => {
      const answer = answers.get(item.id)
      return answer && answer.version > item.version ? answer : item
    }),
  )
  const currentId = ref<string | null>(null)
  const finished = ref(false)
  const reviewing = ref(false)
  const skipped = ref(new Set<string>())

  const byId = computed(() => new Map(items.value.map((item) => [item.id, item])))
  /** What there is to measure, in the frozen order. An item excluded while on screen stays until the person moves on. */
  const queue = computed(() => items.value.filter((item) => item.status !== 'excluded' || item.id === currentId.value).sort((a, b) => a.position - b.position))
  const item = computed(() => (currentId.value ? (byId.value.get(currentId.value) ?? null) : null))
  const slot = computed(() => (currentId.value ? (slots.get(currentId.value) ?? null) : null))

  // --- one slot per visited item --------------------------------------------------------------------
  const draftKey = (id: string) => `draft:${id}`
  const movedKey = (id: string) => `moved:${id}`

  function openSlot(id: string): Slot {
    const existing = slots.get(id)
    if (existing) return existing
    const first = byId.value.get(id)!
    // Detached: opened by a tap, closed with the session
    const scope = effectScope(true)
    const created = scope.run((): Slot => {
      const current = computed(() => byId.value.get(id) ?? first)
      const autosave = useMeasurementAutosave(executionId, current, {
        onSaved: (saved) => {
          answers.set(id, saved)
          options.onSaved(saved)
        },
        onExecutionChanged: options.onExecutionChanged,
        tracker: options.tracker,
      })
      const next: Slot = {
        scope,
        autosave,
        parts: ref(autosave.rows.value.map(toPart)),
        active: ref(0),
        touched: ref(false),
        replace: ref(true),
        sentEmpty: false,
      }
      watch(autosave.rows, () => {
        if (!next.touched.value) follow(next)
      })
      // The stock moved: nothing of it is saved, so leaving asks as for any other loss
      watch(
        autosave.moved,
        (moved) => (moved ? options.tracker?.report(movedKey(id), 'conflict') : options.tracker?.remove(movedKey(id))),
        { flush: 'sync' },
      )
      return next
    })!
    slots.set(id, created)
    return created
  }

  /** Back to what is saved (or on its way). */
  function follow(target: Slot): void {
    target.touched.value = false
    target.parts.value = target.autosave.rows.value.map(toPart)
    target.active.value = Math.max(target.parts.value.length - 1, 0)
    target.replace.value = true
  }

  function problemOf(id: string): MeasureProblem | null {
    const found = slots.get(id)
    if (!found) return null
    const { state, moved, message } = found.autosave
    if (moved.value) return 'moved'
    if (state.value === 'conflict' || state.value === 'error') return state.value
    return message.value ? 'notice' : null
  }

  function statusOf(entry: ExecutionItem): ExecutionItem['status'] {
    const found = slots.get(entry.id)
    if (entry.status === 'excluded' || !found) return entry.status
    if (found.autosave.restarting.value) return 'pending'
    // Sent and not answered yet: the person already counted it
    return ['saving', 'dirty', 'error'].includes(found.autosave.state.value) ? 'counted' : entry.status
  }

  // --- the draft of the item on screen --------------------------------------------------------------
  const parts = computed(() => slot.value?.parts.value ?? [])
  const activeIndex = computed(() => slot.value?.active.value ?? 0)
  const part = computed<TypedPart>(() => parts.value[activeIndex.value] ?? { text: '', unit: null, packageId: null })
  const semi = computed(() => item.value?.item.kind === 'semi_prepared')
  const problem = computed(() => (item.value ? problemOf(item.value.id) : null))
  /** Said before sending: the API would refuse it. */
  const invalid = computed(() => {
    const info = item.value?.item
    if (!info) return null
    return filled(parts.value).map((entry) => inexactMessage(toRow(entry), info)).find((message) => message !== null) ?? null
  })
  /** Excluded, or changed by someone else: there is nothing to type until it is solved. */
  const locked = computed(() => item.value?.status === 'excluded' || problem.value === 'moved' || problem.value === 'conflict')

  const canAdvance = computed(() => {
    const target = item.value
    if (!target) return false
    if (target.status === 'excluded') return true
    if (locked.value || invalid.value) return false
    // The labels are enough for a semi-prepared item
    return filled(parts.value).length > 0 || (semi.value && statusOf(target) === 'counted')
  })
  const canSayNoLabels = computed(
    () => semi.value && item.value !== null && statusOf(item.value) === 'pending' && item.value.labels_read === 0 && filled(parts.value).length === 0 && !locked.value,
  )

  /** The typed parts differ from the ones already sent. */
  function unsent(target: Slot): boolean {
    if (!target.touched.value) return false
    const sent = filled(target.autosave.rows.value.map(toPart)).map(toRow)
    return JSON.stringify(filled(target.parts.value).map(toRow)) !== JSON.stringify(sent)
  }

  /** Something typed on screen that did not go yet. */
  const typing = computed(() => slot.value !== null && filled(parts.value).length > 0 && unsent(slot.value))

  function changed(target: Slot, next: TypedPart[]): void {
    target.touched.value = true
    target.replace.value = false
    target.parts.value = next
    if (!currentId.value) return
    if (filled(next).length > 0 && unsent(target)) options.tracker?.report(draftKey(currentId.value), 'dirty')
    else options.tracker?.remove(draftKey(currentId.value))
  }
  function changeActive(change: Partial<TypedPart>): void {
    const target = slot.value
    if (!target || locked.value) return
    changed(target, target.parts.value.map((entry, index) => (index === target.active.value ? { ...entry, ...change } : entry)))
  }

  function press(key: KeypadKey): void {
    const target = slot.value
    if (!target) return
    changeActive({ text: pressKey(part.value.text, key, { decimals: takesDecimals(part.value), replace: target.replace.value }) })
  }
  const step = (direction: 1 | -1) => changeActive({ text: adjustTyped(part.value.text, quickStep(part.value), direction) })
  const choose = (choice: Pick<TypedPart, 'unit' | 'packageId'>) => changeActive(choice)

  const canAddPart = computed(() => !semi.value && part.value.text !== '' && !invalid.value && parts.value.length < MEASUREMENTS_MAX)
  function addPart(): void {
    const target = slot.value
    if (!target || !item.value || !canAddPart.value) return
    changed(target, [...target.parts.value, { text: '', unit: item.value.item.unit, packageId: null }])
    target.active.value = target.parts.value.length - 1
  }
  function editPart(index: number): void {
    const target = slot.value
    if (!target?.parts.value[index]) return
    target.active.value = index
    target.replace.value = true
  }
  function removePart(index: number): void {
    const target = slot.value
    if (!target || target.parts.value.length < 2) return
    changed(target, target.parts.value.filter((_, position) => position !== index))
    target.active.value = target.parts.value.length - 1
    target.replace.value = true
  }

  // --- sending --------------------------------------------------------------------------------------
  /** Sends the draft on screen, if there is one to send. Does not wait: the slot keeps the answer. */
  function commit(): void {
    const target = slot.value
    const id = currentId.value
    if (!target || !id || !target.touched.value || invalid.value || locked.value) return
    const rows = filled(target.parts.value).map(toRow)
    const send = unsent(target)
    const erased = rows.length === 0 && semi.value && (item.value?.measurements.length ?? 0) > 0
    options.tracker?.remove(draftKey(id))
    target.touched.value = false
    if (rows.length > 0 && send) {
      target.sentEmpty = false
      target.autosave.edit(rows)
      void target.autosave.retry()
    } else if (erased) sendNoPart(target)
    follow(target)
  }
  function sendNoPart(target: Slot): void {
    target.sentEmpty = true
    void target.autosave.noLabels()
  }
  /** What was typed and not sent is dropped ("Pular"). */
  function discard(): void {
    const target = slot.value
    if (!target || !currentId.value) return
    options.tracker?.remove(draftKey(currentId.value))
    // A restart given up: the item goes back to what the server has
    if (target.autosave.restarting.value) target.autosave.acknowledge()
    follow(target)
  }
  function retry(id: string): void {
    const target = slots.get(id)
    if (!target || target.autosave.state.value !== 'error') return
    if (target.sentEmpty) sendNoPart(target)
    else void target.autosave.retry()
  }
  useEventListener(window, 'online', () => {
    for (const [id, { autosave }] of slots) if (autosave.message.value === NETWORK_MESSAGE) retry(id)
  })
  // The phone locked or another app in front: the page may never come back
  useEventListener(document, 'visibilitychange', () => {
    if (document.visibilityState === 'hidden') commit()
  })

  // --- moving --------------------------------------------------------------------------------------
  const pendingItems = computed(() => queue.value.filter((entry) => statusOf(entry) === 'pending'))
  const countedCount = computed(() => queue.value.filter((entry) => statusOf(entry) === 'counted').length)
  /** Every item that needs the person again, the one on screen included. */
  const attention = computed(() => queue.value.filter((entry) => problemOf(entry.id) !== null))
  const index = computed(() => queue.value.findIndex((entry) => entry.id === currentId.value))
  const hasPrevious = computed(() => !finished.value && index.value > 0)

  function finish(): void {
    finished.value = true
    reviewing.value = false
    currentId.value = null
  }
  function goTo(id: string): void {
    const target = openSlot(id)
    if (!target.touched.value) follow(target)
    currentId.value = id
    finished.value = false
  }
  function advance(): void {
    const from = index.value
    const after = queue.value.slice(from + 1)
    if (reviewing.value) return after[0] ? goTo(after[0].id) : finish()
    const open = (entry: ExecutionItem) => statusOf(entry) === 'pending' && !skipped.value.has(entry.id) && entry.id !== currentId.value
    const next = after.find(open) ?? queue.value.slice(0, Math.max(from, 0)).find(open)
    if (next) goTo(next.id)
    else finish()
  }

  /** "Próximo item": sends without waiting and moves on. */
  function next(): void {
    const id = currentId.value
    if (!id || !canAdvance.value) return
    if (problem.value === 'error' && !slot.value?.touched.value) retry(id)
    else commit()
    skipped.value.delete(id)
    advance()
  }
  /** "Pular": nothing is sent, and the item comes back at the end. */
  function skip(): void {
    const target = item.value
    if (!target) return
    discard()
    if (statusOf(target) === 'pending') skipped.value.add(target.id)
    advance()
  }
  /** Any other item, out of the order: what was typed goes, when it can. */
  function visit(id: string): void {
    if (canAdvance.value) commit()
    else discard()
    goTo(id)
  }
  function previous(): void {
    const target = queue.value[index.value - 1]
    if (target) visit(target.id)
  }
  /** "Não há etiquetas" concludes the item, so it moves on as "Próximo item" does. */
  function noLabels(): void {
    const target = slot.value
    if (!target || !canSayNoLabels.value) return
    sendNoPart(target)
    advance()
  }
  /** The skipped items, or whatever the server still says is pending. */
  function measurePending(): void {
    skipped.value.clear()
    reviewing.value = false
    const first = pendingItems.value[0]
    if (first) goTo(first.id)
    else finish()
  }
  function review(): void {
    reviewing.value = true
    const first = queue.value[0]
    if (first) goTo(first.id)
  }
  const restart = () => slot.value?.autosave.restart()
  const acknowledge = () => slot.value?.autosave.acknowledge()

  onScopeDispose(() => {
    for (const [id, { scope }] of slots) {
      options.tracker?.remove(draftKey(id))
      options.tracker?.remove(movedKey(id))
      scope.stop()
    }
    slots.clear()
  })

  return {
    queue, item, index, finished, reviewing, skipped, pendingItems, countedCount, attention, hasPrevious,
    parts, activeIndex, part, semi, slot, problem, invalid, typing, locked, canAdvance, canSayNoLabels, canAddPart,
    press, step, choose, addPart, editPart, removePart,
    next, skip, previous, noLabels, visit, measurePending, review, retry, commit, restart, acknowledge,
  }
}

export type MeasureSession = ReturnType<typeof useMeasureSession>
