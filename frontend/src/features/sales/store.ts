import { defineStore } from 'pinia'
import { computed, markRaw, ref, shallowRef } from 'vue'

import type { ImportResult, ManualLine, PairingProduct, PostingPeriod } from './types'

/** A file refused for a missing column: kept to be sent again with the chosen ones (Sales 37 §8.3). */
export interface RefusedUpload {
  file: File
  headers: string[]
  /** The columns the server recognized, by the name of the form field ("code_column"). */
  detected: Record<string, string>
}

/**
 * The posting being made, on its one page. Memory only: never localStorage nor sessionStorage, so a
 * reload loses it (ADR-002, decision 9). The File stays out of the reactivity, to be sent again with
 * other columns. The two modes keep what they have: switching never erases (decision 248).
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
  const refused = shallowRef<RefusedUpload | null>(null)

  const hasImport = computed(() => imported.value !== null && file.value !== null)
  /** Something that "Cancelar" or a reload would lose: a file read, a line or a typed total. */
  const hasContent = computed(
    () => imported.value !== null || manualLines.value.length > 0 || Boolean(manualRevenue.value?.trim()),
  )

  function setImport(result: ImportResult, upload: File): void {
    source.value = 'file'
    imported.value = result
    file.value = markRaw(upload)
    refused.value = null
    // Other rows: the pairing is resolved again
    pairing.value = null
  }

  /** A new file was refused: the one read before goes, so nobody posts it thinking it is another. */
  function clearImport(): void {
    imported.value = null
    file.value = null
    pairing.value = null
  }

  function setRefused(next: RefusedUpload | null): void {
    refused.value = next
  }

  /** Only the mode: nothing is erased (decision 248). */
  function setSource(next: 'file' | 'manual'): void {
    source.value = next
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

  /** After a posting: one mode and the period go; the other mode stays. */
  function resetSource(mode: 'file' | 'manual'): void {
    if (mode === 'file') {
      clearImport()
      refused.value = null
    } else {
      manualLines.value = []
      manualRevenue.value = null
    }
    period.value = null
  }

  /** "Cancelar". */
  function reset(): void {
    source.value = null
    clearImport()
    refused.value = null
    period.value = null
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
    hasContent,
    refused,
    setImport,
    clearImport,
    setRefused,
    setSource,
    setPeriod,
    setPairing,
    updateProduct,
    addLine,
    removeLine,
    setQuantity,
    resetSource,
    reset,
  }
})
