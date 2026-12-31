import { computed, inject, provide, reactive, ref, type InjectionKey, type Ref } from 'vue'

import type { SaveState } from '../types'

/** What the header shows: one state for the whole screen (§9.5). */
export type SaveIndicatorState = 'saving' | 'error' | 'saved' | null

export interface SaveTracker {
  report(itemId: string, state: SaveState, savedAt?: string | null): void
  remove(itemId: string): void
  indicator: Ref<SaveIndicatorState>
  /** The time of the last answer, or the last_saved_at of the API when the screen opened. */
  lastSavedAt: Ref<string | null>
  /** Something not saved yet: "Enviar contagem" waits and leaving asks. */
  blocking: Ref<boolean>
  /** A save on its way or about to go: waiting for it may be enough (Stock-Count 70 §6.3). */
  pending: Ref<boolean>
}

export const SAVE_TRACKER: InjectionKey<SaveTracker> = Symbol('stock-count-save-tracker')

/** The save state of every item of the screen, summed up. */
export function createSaveTracker(initialSavedAt: string | null = null): SaveTracker {
  const states = reactive(new Map<string, SaveState>())
  const lastSavedAt = ref<string | null>(initialSavedAt)

  const all = computed(() => [...states.values()])
  const indicator = computed<SaveIndicatorState>(() => {
    if (all.value.includes('saving')) return 'saving'
    if (all.value.includes('error')) return 'error'
    return lastSavedAt.value ? 'saved' : null
  })
  const blocking = computed(() => all.value.some((state) => state === 'dirty' || state === 'saving' || state === 'error' || state === 'conflict'))
  const pending = computed(() => all.value.some((state) => state === 'dirty' || state === 'saving'))

  return {
    report(itemId, state, savedAt) {
      states.set(itemId, state)
      if (savedAt && (!lastSavedAt.value || savedAt > lastSavedAt.value)) lastSavedAt.value = savedAt
    },
    remove(itemId) {
      states.delete(itemId)
    },
    indicator,
    lastSavedAt,
    blocking,
    pending,
  }
}

/** The screen owns the tracker; each item card reports to it. */
export function provideSaveTracker(initialSavedAt: string | null = null): SaveTracker {
  const tracker = createSaveTracker(initialSavedAt)
  provide(SAVE_TRACKER, tracker)
  return tracker
}

export const injectSaveTracker = (): SaveTracker | null => inject(SAVE_TRACKER, null)
