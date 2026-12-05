import { defineStore } from 'pinia'
import { shallowRef } from 'vue'

import type { RoutineFormValues } from './types'

/** The routine form kept while "Criar novo grupo" runs (Stock-Count 09 §9.5). */
export interface RoutineDraft {
  mode: 'new' | 'edit'
  routineId: string | null
  values: RoutineFormValues
}

/**
 * Memory of the routine form, in memory only (D1, as the sales draft, ADR-002): a reload goes back
 * to an empty form, and nothing is written to the browser storage.
 */
export const useRoutineDraftStore = defineStore('stock-count-routine-draft', () => {
  const draft = shallowRef<RoutineDraft | null>(null)

  function keep(next: RoutineDraft): void {
    draft.value = next
  }

  /** The draft of this form, once: reading it clears it. Another form gets nothing (and clears it). */
  function take(mode: RoutineDraft['mode'], routineId: string | null): RoutineDraft | null {
    const current = draft.value
    draft.value = null
    return current && current.mode === mode && current.routineId === routineId ? current : null
  }

  function clear(): void {
    draft.value = null
  }

  return { keep, take, clear }
})
