import { defineStore } from 'pinia'
import { computed, markRaw, ref, shallowRef } from 'vue'

import type { ImportResult, PairingProduct, PostingPeriod } from './types'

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
  /** The pairing of the uploaded rows (Sales 12): resolved once, then changed row by row (D1). */
  const pairing = shallowRef<PairingProduct[] | null>(null)

  const hasImport = computed(() => imported.value !== null && file.value !== null)

  function setImport(result: ImportResult, upload: File): void {
    source.value = 'file'
    imported.value = result
    file.value = markRaw(upload)
    // Other rows: the pairing is resolved again
    pairing.value = null
  }

  function setPeriod(next: PostingPeriod | null): void {
    period.value = next
  }

  function setPairing(products: PairingProduct[]): void {
    pairing.value = products
  }

  /** Replaces one product of the pairing (same key). */
  function updateProduct(next: PairingProduct): void {
    pairing.value = (pairing.value ?? []).map((product) => (product.key === next.key ? next : product))
  }

  function reset(): void {
    source.value = null
    imported.value = null
    file.value = null
    period.value = null
    pairing.value = null
  }

  return { source, imported, file, period, pairing, hasImport, setImport, setPeriod, setPairing, updateProduct, reset }
})
