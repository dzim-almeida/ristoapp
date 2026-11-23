import { useQueryClient } from '@tanstack/vue-query'
import { computed, ref } from 'vue'

import { toApiError } from '@/shared/api/errors'

import { ITEM_GONE, MARK_ERROR, salesKeys } from '../constants'
import { salesService } from '../service'
import { usePostingDraftStore } from '../store'
import type { ManualKind, ProductOption } from '../types'
import { countFilled, manualKey, missingQuantity } from '../utils'

/**
 * The lines of the manual entry (Sales 13 §10): adding, removing and typing are local; only
 * "Marcar como revenda e adicionar" writes, and the item enters only if the marking works (D3).
 */
export function useManualLines() {
  const draft = usePostingDraftStore()
  const queryClient = useQueryClient()

  /** The id of the item being marked. */
  const marking = ref<string | null>(null)
  const markError = ref<string | null>(null)

  const lines = computed(() => draft.manualLines)
  const filled = computed(() => countFilled(draft.manualLines))
  const missing = computed(() => missingQuantity(draft.manualLines))

  function addLine(kind: ManualKind, option: Pick<ProductOption, 'id' | 'name' | 'subtitle'>): string {
    const key = manualKey(kind, option.id)
    draft.addLine({ key, kind, id: option.id, name: option.name, subtitle: option.subtitle, quantity: null })
    return key
  }

  /** Adds the option, marking it first when it is not resale yet; the key of the line, or null. */
  async function add(option: ProductOption): Promise<string | null> {
    markError.value = null
    if (!option.markable) return addLine(option.group === 'recipe' ? 'recipe' : 'resale_item', option)
    if (marking.value) return null
    marking.value = option.id
    try {
      const item = await salesService.markItemAsResale(option.id)
      // The pairing and this search now see the item as resale (§8)
      void queryClient.invalidateQueries({ queryKey: [...salesKeys.all, 'options'] })
      return addLine('resale_item', { id: item.id, name: item.name, subtitle: `Insumo · ${item.category}` })
    } catch (failure) {
      const error = toApiError(failure)
      if (error.code === 'ITEM_NOT_MARKABLE') markError.value = error.message
      else if (error.code === 'ITEM_NOT_FOUND') markError.value = ITEM_GONE
      else markError.value = MARK_ERROR
      return null
    } finally {
      marking.value = null
    }
  }

  return {
    lines,
    filled,
    missing,
    marking,
    markError,
    add,
    remove: draft.removeLine,
    setQuantity: draft.setQuantity,
  }
}
