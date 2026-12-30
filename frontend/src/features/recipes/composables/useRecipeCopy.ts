import { computed, type Ref } from 'vue'
import { useRoute } from 'vue-router'

import { recipeCopyValues } from '../schemas/recipe-form.schema'
import { groupOf } from '../utils'
import { useRecipe } from './useRecipe'
import { useRecipeCategoryOptions } from './useRecipeCategoryOptions'

/**
 * "Duplicar" (Tech-spec 37 §6.6): /fichas-tecnicas/nova?copiar={id} reads the recipe and gives the
 * values the registration starts from. Nothing is saved here (D3).
 */
export function useRecipeCopy(enabled: Ref<boolean>) {
  const route = useRoute()
  const sourceId = computed(() => (enabled.value && typeof route.query.copiar === 'string' && route.query.copiar) || null)
  const { query, recipe: source, notFound, loadError } = useRecipe(sourceId)

  /** An old dish with portions to solve: a copy would repeat the doubt (Tech-spec 30). */
  const blocked = computed(() => source.value?.recipe_type === 'final_dish' && source.value.portions > 1)

  const categories = useRecipeCategoryOptions(
    () => (source.value ? groupOf(source.value.recipe_type) : undefined),
    () => source.value !== undefined && !blocked.value,
  )
  const values = computed(() => {
    if (!source.value || blocked.value || categories.isPending.value) return null
    return recipeCopyValues(source.value, categories.data.value?.map((option) => option.id) ?? null)
  })

  return {
    sourceId,
    source,
    blocked,
    /** null until the recipe and the categories of its group arrive. */
    values,
    notFound,
    loadError,
    retry: () => void query.refetch(),
  }
}
