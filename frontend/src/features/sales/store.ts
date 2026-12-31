import { defineStore } from 'pinia'
import { computed, markRaw, ref, shallowRef } from 'vue'

import type { ImportResult, ManualLine, PairingProduct, PostingPeriod } from './types'

/**
 * The posting being made, shared by its steps (upload, pairing, review). Memory only: never
 * localStorage nor sessionStorage, so a reload loses it (ADR-002, decision 9). The File stays out
 * of the reactivity, to be sent again with other columns.
 */
export const usePostingDraftStore = defineStore('sales-posting-draft', () => {
  const source = ref<'file' | 'manual' | null>(null)
  const imported = shallowRef<ImportResult | null>(null)
  const file = shallowRef<File | null>(null)
  const period = ref<PostingPeriod | null>(null)
  /** The pairing of the uploaded rows (Sales 12): resolved once, then changed row by row (D1). */
  const pairing = shallowRef<PairingProduct[] | null>(null)
  /** The manual entry (Sales 13): the newest line first. */
  const manualLines = ref<ManualLine[]>([])
  /** The total sold in the period of the manual entry, optional (Sales 25). */
  const manualRevenue = ref<string | null>(null)

  const hasImport = computed(() => imported.value !== null && file.value !== null)

  function setImport(result: ImportResult, upload: File): void {
    source.value = 'file'
    imported.value = result
    file.value = markRaw(upload)
    // Other rows: the pairing is resolved again
    pairing.value = null
    manualLines.value = []
    manualRevenue.value = null
  }

  /** Switching the mode keeps the period and clears the other mode (Sales 13 D5). */
  function setSource(next: 'file' | 'manual'): void {
    if (source.value === next) return
    source.value = next
    if (next === 'manual') {
      imported.value = null
      file.value = null
      pairing.value = null
    } else {
      manualLines.value = []
      manualRevenue.value = null
    }
  }

  /** On top, once per destination. */
  function addLine(line: ManualLine): void {
    if (manualLines.value.some((current) => current.key === line.key)) return
    source.value = 'manual'
    manualLines.value = [line, ...manualLines.value]
  }

  function removeLine(key: string): void {
    manualLines.value = manualLines.value.filter((line) => line.key !== key)
  }

  function setQuantity(key: string, quantity: string | null): void {
    const line = manualLines.value.find((current) => current.key === key)
    if (line) line.quantity = quantity
  }

  function setManualRevenue(value: string | null): void {
    manualRevenue.value = value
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
    manualLines.value = []
    manualRevenue.value = null
  }

  return {
    source,
    imported,
    file,
    period,
    pairing,
    manualLines,
    manualRevenue,
    setManualRevenue,
    hasImport,
    setImport,
    setSource,
    setPeriod,
    setPairing,
    updateProduct,
    addLine,
    removeLine,
    setQuantity,
    reset,
  }
})
