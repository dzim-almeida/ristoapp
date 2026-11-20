import { defineStore } from 'pinia'
import { computed, markRaw, ref, shallowRef } from 'vue'

import type { ImportResult, PostingPeriod } from './types'

/**
 * The posting being made, shared by its steps (upload, pairing, review). Memory only: never
 * localStorage nor sessionStorage, so a reload loses it (ADR-002, decision 9). The File stays out
 * of the reactivity, to be sent again with other columns.
 */
export const usePostingDraftStore = defineStore('sales-posting-draft', () => {
  const source = ref<'file' | null>(null)
  const imported = shallowRef<ImportResult | null>(null)
  const file = shallowRef<File | null>(null)
  const period = ref<PostingPeriod | null>(null)

  const hasImport = computed(() => imported.value !== null && file.value !== null)

  function setImport(result: ImportResult, upload: File): void {
    source.value = 'file'
    imported.value = result
    file.value = markRaw(upload)
  }

  function setPeriod(next: PostingPeriod | null): void {
    period.value = next
  }

  function reset(): void {
    source.value = null
    imported.value = null
    file.value = null
    period.value = null
  }

  return { source, imported, file, period, hasImport, setImport, setPeriod, reset }
})
