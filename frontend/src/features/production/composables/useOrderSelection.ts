import { useQueryClient } from '@tanstack/vue-query'
import { computed, ref } from 'vue'

import { productionKeys, SELECTION_MAX } from '../constants'
import { orderVolumeSchema } from '../schemas/new-order.schema'
import type { OrderLinePayload, SelectionLine } from '../types'
import { trimDecimal } from '../utils'
import { useProductionApi } from './useProductionApi'

/** "Informe um volume maior que zero." or null: the same rule as the API's OrderQuantity. */
export function volumeError(quantity: string | null): string | null {
  const parsed = orderVolumeSchema.safeParse(quantity ?? '')
  return parsed.success ? null : (parsed.error.issues[0]?.message ?? null)
}

/**
 * The recipes chosen in the Nova Produção, in order, each with its volume (Production 05 §8). A
 * recipe enters once; its volume starts at the recipe's yield (decision 33).
 */
export function useOrderSelection() {
  const { api, key } = useProductionApi()
  const queryClient = useQueryClient()
  const lines = ref<SelectionLine[]>([])
  const adding = ref(false)

  const full = computed(() => lines.value.length >= SELECTION_MAX)
  const chosenIds = computed(() => lines.value.map((line) => line.recipe.id))

  /** Reads the recipe (the list does not bring the yield, D1) and appends its card. */
  async function add(recipeId: string): Promise<boolean> {
    if (full.value || chosenIds.value.includes(recipeId)) return false
    adding.value = true
    try {
      const recipe = await queryClient.fetchQuery({
        queryKey: key(productionKeys.recipe(recipeId)),
        queryFn: () => api.getRecipe(recipeId),
      })
      // A second click while the first one loaded
      if (full.value || chosenIds.value.includes(recipeId)) return false
      lines.value = [
        ...lines.value,
        { recipe, quantity: trimDecimal(recipe.yield_quantity), recipeError: null, quantityError: null },
      ]
      return true
    } finally {
      adding.value = false
    }
  }

  function setQuantity(index: number, quantity: string | null): void {
    lines.value = lines.value.map((line, at) => (at === index ? { ...line, quantity, quantityError: null } : line))
  }

  function remove(index: number): void {
    lines.value = lines.value.filter((_, at) => at !== index)
  }

  function clear(): void {
    lines.value = []
  }

  /** Errors the API gave to some lines (Production 05 §10): by index of the request. */
  function setErrors(errors: Record<number, { recipe?: string; quantity?: string }>): void {
    lines.value = lines.value.map((line, at) => ({
      ...line,
      recipeError: errors[at]?.recipe ?? line.recipeError,
      quantityError: errors[at]?.quantity ?? line.quantityError,
    }))
  }

  const valid = computed(
    () => lines.value.length > 0 && lines.value.every((line) => !line.recipeError && volumeError(line.quantity) === null),
  )
  /** The body of the preview and of the opening; null while some card is invalid. */
  const payload = computed<OrderLinePayload[] | null>(() =>
    valid.value ? lines.value.map((line) => ({ recipe_id: line.recipe.id, quantity: line.quantity! })) : null,
  )

  return { lines, adding, full, chosenIds, add, setQuantity, remove, clear, setErrors, valid, payload }
}
