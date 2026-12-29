import { computed, reactive, ref, watch, type Ref } from 'vue'

import { PURCHASE_LIST_ITEMS_MAX } from '../schemas/purchase-list.schema'
import type { PurchaseItemOption, PurchaseListDetail, PurchaseListFormValues, PurchaseListFrequency } from '../types'
import { cloneListValues, countListChanges, listItemFromOption, localToday, nextWeekdayDate, previewNextDates, toListValues } from '../utils'

/**
 * Values and baseline of the purchase list form (Purchasing 16 §8.4), as `usePurchaseDraftForm` does for the draft.
 * `baseline` is the last saved state; "dirty" is `changeCount > 0`. `now` is read once per mount.
 */
export function usePurchaseListForm(detail: Ref<PurchaseListDetail | null>) {
  const now = new Date()
  const today = localToday(now)
  const baseline = ref<PurchaseListFormValues>(toListValues(detail.value, now))
  const values = reactive<PurchaseListFormValues>(cloneListValues(baseline.value))

  const changeCount = computed(() => countListChanges(values, baseline.value))
  const isDirty = computed(() => changeCount.value > 0)

  /** Items picked in the search and not saved yet. */
  const pendingItemIds = computed(() => {
    const saved = new Set(baseline.value.items.map((each) => each.item.id))
    return values.items.map((each) => each.item.id).filter((id) => !saved.has(id))
  })

  const preview = computed(() => previewNextDates(values, today))

  function snapshot(): PurchaseListFormValues {
    return cloneListValues(values)
  }

  /** false when the item is already in the list or the limit of 100 is reached. */
  function addItem(option: PurchaseItemOption): boolean {
    if (values.items.some((each) => each.item.id === option.item.id) || values.items.length >= PURCHASE_LIST_ITEMS_MAX) return false
    values.items.push(listItemFromOption(option, values.items.length))
    return true
  }

  function removeItem(itemId: string): void {
    const index = values.items.findIndex((each) => each.item.id === itemId)
    if (index >= 0) values.items.splice(index, 1)
  }

  // On a new list "Começa em" follows the chosen weekdays (the first day that falls on one of them) until the user types a date
  const creating = computed(() => detail.value === null)
  const startsOnTyped = ref(false)
  function followStartsOn(): void {
    if (!creating.value || startsOnTyped.value) return
    values.startsOn = nextWeekdayDate(today, values.frequency === 'weekly' ? values.weekdays : [])
    values.startsOnChanged = values.startsOn !== baseline.value.startsOn
  }

  function setWeekdays(days: number[]): void {
    values.weekdays = days
    followStartsOn()
  }

  /** The days and the day of the month belong to one frequency each: the other ones are cleared. */
  function setFrequency(frequency: PurchaseListFrequency): void {
    values.frequency = frequency
    if (frequency !== 'weekly') values.weekdays = []
    if (frequency !== 'monthly') values.monthDay = null
    followStartsOn()
  }

  /** `null` while the typed text is not a real day; only a date that differs from the saved one is "changed". */
  function setStartsOn(day: string | null): void {
    startsOnTyped.value = true
    values.startsOn = day
    values.startsOnChanged = day !== baseline.value.startsOn
  }

  function load(next: PurchaseListFormValues): void {
    Object.assign(values, cloneListValues(next))
  }

  /** After a save or a reload: the new state becomes the baseline and the form. */
  function reseed(next: PurchaseListDetail): void {
    baseline.value = toListValues(next, now)
    load(baseline.value)
  }

  function discard(): void {
    load(baseline.value)
  }

  // The list of the route arrived or changed under a clean form: follow it
  watch(
    () => detail.value?.updated_at,
    () => {
      if (detail.value && !isDirty.value) reseed(detail.value)
    },
  )

  return { values, baseline, today, changeCount, isDirty, pendingItemIds, preview, snapshot, addItem, removeItem, setFrequency, setWeekdays, setStartsOn, reseed, discard }
}
