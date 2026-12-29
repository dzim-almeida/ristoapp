import { computed, reactive, ref, watch, type Ref } from 'vue'

import type { DraftLine, ItemSupplier, Purchase, PurchaseDraftValues } from '../types'
import { countDraftChanges, lineFromItem, priceForSupplier } from '../utils'
import { PURCHASE_ITEMS_MAX } from '../schemas/purchase.schema'

const emptyValues = (): PurchaseDraftValues => ({ name: '', description: '', lines: [] })

/** A copy by hand: structuredClone rejects the reactive proxies (`purchasing/learn/2026-12-18-vue-reactive-proxies-break-structuredclone.md`). */
function cloneLine(line: DraftLine): DraftLine {
  return {
    ...line,
    item: { ...line.item },
    packages: line.packages ? line.packages.map((each) => ({ ...each })) : null,
    stock: line.stock ? { ...line.stock } : null,
    lastPurchase: line.lastPurchase ? { ...line.lastPurchase } : null,
  }
}

export function cloneValues(values: PurchaseDraftValues): PurchaseDraftValues {
  return { name: values.name, description: values.description, lines: values.lines.map((line) => cloneLine(line as DraftLine)) }
}

function toValues(purchase: Purchase | null): PurchaseDraftValues {
  if (purchase === null) return emptyValues()
  return { name: purchase.name, description: purchase.description ?? '', lines: purchase.items.map(lineFromItem) }
}

/**
 * Values, lines and the baseline of the draft screen (Purchasing 06 §8.4). `baseline` is the last saved state;
 * "dirty" is `changeCount > 0` over the normalized values. A `seed` (the list of Purchasing 17) fills the values of a purchase that
 * does not exist yet while the baseline stays empty, so the form is dirty from the start: nothing was saved.
 */
export function usePurchaseDraftForm(purchase: Ref<Purchase | null>, seed?: Ref<PurchaseDraftValues | null>) {
  const baseline = ref<PurchaseDraftValues>(toValues(purchase.value))
  const values = reactive<PurchaseDraftValues>(cloneValues(baseline.value))
  let seeded = false
  /** One open line at a time; a new line opens at once. */
  const openKey = ref<string | null>(null)

  const lines = computed(() => values.lines as DraftLine[])
  const changeCount = computed(() => countDraftChanges(values, baseline.value))
  const isDirty = computed(() => changeCount.value > 0)

  function snapshot(): PurchaseDraftValues {
    return cloneValues(values)
  }

  function addLine(line: DraftLine): boolean {
    if (lines.value.some((each) => each.key === line.key) || lines.value.length >= PURCHASE_ITEMS_MAX) return false
    values.lines.push(cloneLine(line))
    openKey.value = line.key
    return true
  }

  function removeLine(key: string): void {
    values.lines.splice(
      values.lines.findIndex((line) => line.key === key),
      1,
    )
    if (openKey.value === key) openKey.value = null
  }

  function updateLine(key: string, patch: Partial<DraftLine>): void {
    const line = lines.value.find((each) => each.key === key)
    if (line) Object.assign(line, patch)
  }

  /** The supplier of a line changes: the reference price follows it (decision 11, Purchasing 02 D6). */
  function setSupplier(key: string, supplier: ItemSupplier | null): void {
    const line = lines.value.find((each) => each.key === key)
    if (line) Object.assign(line, {
        supplierId: supplier?.supplier.id ?? null,
        supplierName: supplier?.supplier.name ?? null,
        ...priceForSupplier(line, supplier),
      })
  }

  function toggle(key: string): void {
    openKey.value = openKey.value === key ? null : key
  }

  function load(next: PurchaseDraftValues): void {
    Object.assign(values, cloneValues(next))
  }

  /** After a save or a reload: the new state becomes the baseline and the form. */
  function reseed(next: Purchase): void {
    baseline.value = toValues(next)
    load(baseline.value)
  }

  function discard(): void {
    load(baseline.value)
    openKey.value = null
  }

  /** The seed fills the form once, while it is still untouched; what the user typed is never overwritten. */
  function applySeed(): void {
    if (seeded || !seed?.value || purchase.value !== null || isDirty.value) return
    seeded = true
    load(seed.value)
  }
  applySeed()
  if (seed) watch(seed, applySeed)

  // The purchase of the route arrived or changed under a clean form: follow it
  watch(
    () => purchase.value?.updated_at,
    () => {
      if (purchase.value && !isDirty.value) reseed(purchase.value)
    },
  )

  return { values, lines, baseline, openKey, changeCount, isDirty, snapshot, addLine, removeLine, updateLine, setSupplier, toggle, reseed, discard }
}
