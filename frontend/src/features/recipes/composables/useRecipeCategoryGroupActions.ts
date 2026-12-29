import { useMutation, useQueryClient } from '@tanstack/vue-query'
import { computed, ref, shallowRef, type Ref } from 'vue'

import { toApiError } from '@/shared/api/errors'

import { RECIPE_CATEGORY_GONE_NOTICE, RECIPE_GROUP_LABELS, recipeKeys } from '../constants'
import { recipesService } from '../service'
import type { RecipeCategory, RecipeGroup } from '../types'

/** The category has recipes of the group: nothing to offer, only the API's explanation. */
export interface UnlinkExplanation {
  title: string
  body: string
}

/**
 * Link and unlink of a recipe category to the group of the tab (Tech-spec 21 §9). Unlinking asks
 * first and explains the 409 of a category in use; linking is done by RecipeLinkCategoryDialog
 * through `link`, which leaves the errors to the dialog. Every write reloads the recipes feature.
 */
export function useRecipeCategoryGroupActions(
  group: Ref<RecipeGroup>,
  announce: (message: string, tone?: 'success' | 'danger') => void,
) {
  const queryClient = useQueryClient()

  const pending = shallowRef<RecipeCategory | null>(null)
  const explanation = shallowRef<UnlinkExplanation | null>(null)
  const dialogError = ref<string | null>(null)
  const mutation = useMutation({ mutationFn: (run: () => Promise<unknown>) => run(), gcTime: 0 })
  const busy = computed(() => mutation.isPending.value)

  const label = computed(() => RECIPE_GROUP_LABELS[group.value])

  const confirmation = computed(() => {
    const category = pending.value
    if (!category) return null
    return {
      title: `Tirar «${category.name}» do grupo ${label.value}?`,
      body: `As fichas de ${label.value} não podem usar esta categoria depois.`,
      confirmLabel: 'Tirar do grupo',
    }
  })

  async function reload(): Promise<void> {
    await queryClient.invalidateQueries({ queryKey: recipeKeys.all })
  }

  function requestUnlink(category: RecipeCategory): void {
    if (busy.value) return
    dialogError.value = null
    pending.value = category
  }

  async function confirmUnlink(): Promise<void> {
    const category = pending.value
    if (!category || busy.value) return
    dialogError.value = null
    const target = group.value
    try {
      await mutation.mutateAsync(() => recipesService.unlinkCategoryGroup(category.id, target))
    } catch (error) {
      const apiError = toApiError(error)
      if (apiError.code === 'CATEGORY_NOT_FOUND') {
        pending.value = null
        announce(RECIPE_CATEGORY_GONE_NOTICE)
        await reload()
      } else if (apiError.code === 'CATEGORY_IN_USE_IN_RECIPE_GROUP') {
        pending.value = null
        explanation.value = { title: `«${category.name}» tem fichas em ${RECIPE_GROUP_LABELS[target]}`, body: apiError.message }
        await reload()
      } else {
        // CATEGORY_NOT_IN_RECIPE_GROUP of a stale list, FORBIDDEN_ROLE, network, 5xx
        dialogError.value = apiError.message
        if (apiError.code === 'CATEGORY_NOT_IN_RECIPE_GROUP') await reload()
      }
      return
    } finally {
      mutation.reset()
    }
    pending.value = null
    announce(`«${category.name}» saiu do grupo ${RECIPE_GROUP_LABELS[target]}.`)
    await reload()
  }

  function cancelUnlink(): void {
    if (busy.value) return
    pending.value = null
    dialogError.value = null
  }

  /** Links a category to the group; the errors are thrown for the dialog to show. */
  async function link(category: RecipeCategory): Promise<void> {
    const target = group.value
    await mutation.mutateAsync(() => recipesService.linkCategoryGroup(category.id, target))
    mutation.reset()
    announce(`«${category.name}» entrou no grupo ${RECIPE_GROUP_LABELS[target]}.`)
    await reload()
  }

  return {
    confirmOpen: computed(() => pending.value !== null),
    confirmation,
    dialogError,
    explanation,
    closeExplanation: () => (explanation.value = null),
    busy,
    requestUnlink,
    confirmUnlink,
    cancelUnlink,
    link,
  }
}
