import { useMutation, useQueryClient } from '@tanstack/vue-query'
import { computed, nextTick, onScopeDispose, ref, shallowRef, watch, type Ref } from 'vue'

import { toApiError, type ApiError } from '@/shared/api/errors'
import { compareDecimal } from '@/shared/utils/decimal'

import { UNIT_CHANGE_DEBOUNCE_MS, UNIT_CHANGE_TOUCHES } from '../constants'
import {
  correctedRecipes,
  parseUnitChange,
  type RecipeCorrections,
  type UnitChangeConversion,
  type UnitChangePayload,
  type UnitChangePreview,
  type UnitChangeValues,
} from '../schemas/unit-change.schema'
import { inventoryService } from '../service'
import type { Item } from '../types'
import { useItemCache } from './useItem'

/** Something the API said; `itemId` is the item that took the place of this one. */
export interface UnitChangeProblem {
  message: string
  field?: 'unit' | 'quantity'
  itemId?: string
}

export type UnitChangeOutcome =
  | { kind: 'done'; item: Item }
  | { kind: 'password'; message: string }
  /** Something else changed: a new preview is on screen, to be checked again. */
  | { kind: 'review'; message: string }
  /** The first screen has to be seen again: the stock changed, or something blocks. */
  | { kind: 'fields'; message: string | null }
  | { kind: 'zero'; message: string }
  /** Nothing was written, or nobody knows: the same confirmation can go again (the token makes it safe). */
  | { kind: 'failed'; problem: UnitChangeProblem }
  | { kind: 'stopped' }

const FIELDS: Record<string, UnitChangeProblem['field']> = {
  unit: 'unit',
  new_quantity: 'quantity',
  equivalent: 'quantity',
  'equivalent.quantity': 'quantity',
  'equivalent.unit': 'quantity',
}

function toProblem(error: ApiError): UnitChangeProblem {
  if (error.code === 'ITEM_REPLACED') return { message: error.message, itemId: error.fields.replaced_by_id }
  const named = Object.keys(error.fields).find((name) => FIELDS[name])
  return named ? { message: error.fields[named]!, field: FIELDS[named] } : { message: error.message }
}

/** The change of the unit of an item (Inventory 64 §6): the preview while typing and the confirmation. */
export function useUnitChange(item: Ref<Item | undefined>) {
  const queryClient = useQueryClient()
  const cache = useItemCache()

  const values = ref<UnitChangeValues>({ unit: null, quantity: null, equivalentUnit: 'g' })
  const corrections = ref<RecipeCorrections>({})
  const hasStock = computed(() => (item.value ? compareDecimal(item.value.stock, '0') > 0 : false))
  const typed = computed(() => parseUnitChange(values.value, hasStock.value))

  const preview = shallowRef<UnitChangePreview | null>(null)
  const problem = ref<UnitChangeProblem | null>(null)
  const previewMutation = useMutation({
    mutationFn: ({ itemId, body }: { itemId: string; body: UnitChangeConversion }) => inventoryService.previewUnitChange(itemId, body),
    gcTime: 0,
  })
  const confirmMutation = useMutation({
    mutationFn: ({ itemId, body }: { itemId: string; body: UnitChangePayload }) => inventoryService.changeUnit(itemId, body),
    gcTime: 0,
  })

  // --- preview -----------------------------------------------------------------------------
  let latest = 0 // the answer of an older question is thrown away
  let timer: ReturnType<typeof setTimeout> | undefined
  const waiting = ref(false)

  async function load(): Promise<void> {
    clearTimeout(timer)
    const body = typed.value.conversion
    const itemId = item.value?.id
    const request = ++latest
    if (!body || !itemId) {
      waiting.value = false
      return
    }
    waiting.value = true
    try {
      const answer = await previewMutation.mutateAsync({ itemId, body })
      if (request !== latest) return
      preview.value = answer
      problem.value = null
    } catch (error) {
      if (request !== latest) return
      const api = toApiError(error)
      preview.value = null
      if (api.code === 'FORBIDDEN_ROLE' && (await cache.lostTheRole())) return
      // The item is not the one on screen any more: ask it again before saying so (a watcher clears the message)
      if (['UNIT_CHANGE_QUANTITY_MISMATCH', 'ITEM_REPLACED', 'ITEM_NOT_FOUND'].includes(api.code)) {
        await cache.refresh(itemId)
        await nextTick()
      }
      problem.value = toProblem(api)
    } finally {
      if (request === latest) waiting.value = false
    }
  }

  const question = computed(() => (typed.value.conversion ? JSON.stringify(typed.value.conversion) : null))
  // Another conversion: what was shown and what was corrected belong to the older one
  watch(question, (current) => {
    clearTimeout(timer)
    latest += 1
    preview.value = null
    problem.value = null
    corrections.value = {}
    waiting.value = current !== null
    if (current !== null) timer = setTimeout(() => void load(), UNIT_CHANGE_DEBOUNCE_MS)
  })
  onScopeDispose(() => {
    clearTimeout(timer)
    latest += 1
  })

  watch(
    () => item.value?.base_unit,
    (base) => {
      if (base) values.value = { ...values.value, equivalentUnit: base }
    },
    { immediate: true },
  )
  // The question itself changed (with or without stock): the number typed answered the other one
  watch(hasStock, () => (values.value = { ...values.value, quantity: null }))

  // --- confirmation ------------------------------------------------------------------------
  async function reviewAgain(message: string): Promise<UnitChangeOutcome> {
    const before = preview.value?.item.stock
    const kept = corrections.value
    await cache.refresh(item.value!.id)
    await nextTick()
    await load()
    const ids = new Set(preview.value?.recipes.map((recipe) => recipe.recipe_id))
    corrections.value = Object.fromEntries(Object.entries(kept).filter(([id]) => ids.has(id)))
    // "10 kg are 50 un" says nothing about 8 kg: the person looks at the number again
    const sameStock = before !== undefined && preview.value?.item.stock === before
    return preview.value?.review_token && sameStock ? { kind: 'review', message } : { kind: 'fields', message }
  }

  async function handle(itemId: string, error: unknown): Promise<UnitChangeOutcome> {
    const api = toApiError(error)
    switch (api.code) {
      case 'INVALID_PASSWORD':
        return { kind: 'password', message: api.message }
      case 'UNIT_CHANGE_REVIEW_STALE':
      case 'UNIT_CHANGE_QUANTITY_MISMATCH':
      case 'UNIT_CHANGE_RECIPE_INVALID':
        return reviewAgain(api.message)
      case 'UNIT_CHANGE_BLOCKED':
        await load() // brings the blocks, which the first screen lists
        return { kind: 'fields', message: preview.value?.blocks.length ? null : api.message }
      case 'UNIT_CHANGE_ZERO_QUANTITY':
        return { kind: 'zero', message: api.message }
      case 'ITEM_REPLACED':
      case 'ITEM_NOT_FOUND':
        await cache.refresh(itemId) // the page turns into the notice of the item that took its place
        return { kind: 'failed', problem: toProblem(api) }
      case 'FORBIDDEN_ROLE':
        if (await cache.lostTheRole()) return { kind: 'stopped' }
    }
    return { kind: 'failed', problem: { message: toProblem(api).message } }
  }

  async function confirm(password: string): Promise<UnitChangeOutcome> {
    const current = item.value
    const token = preview.value?.review_token
    const conversion = typed.value.conversion
    if (confirmMutation.isPending.value || waiting.value || !current || !token || !conversion) return { kind: 'stopped' }
    const recipes = correctedRecipes(preview.value!.recipes, corrections.value)
    try {
      const { item: created } = await confirmMutation.mutateAsync({
        itemId: current.id,
        body: { ...conversion, review_token: token, recipes, password },
      })
      // Nothing refetches here: this page is about to close, and the next ones ask again
      for (const queryKey of UNIT_CHANGE_TOUCHES) void queryClient.invalidateQueries({ queryKey, refetchType: 'none' })
      cache.apply(created)
      return { kind: 'done', item: created }
    } catch (error) {
      return await handle(current.id, error)
    } finally {
      confirmMutation.reset() // the password does not stay in the cache
    }
  }

  return {
    values,
    corrections,
    hasStock,
    /** Message of the quantity as typed, before any request. */
    typedError: computed(() => typed.value.error),
    preview,
    problem,
    isPreviewing: computed(() => waiting.value),
    retryPreview: load,
    confirm,
    isConfirming: computed(() => confirmMutation.isPending.value),
  }
}
