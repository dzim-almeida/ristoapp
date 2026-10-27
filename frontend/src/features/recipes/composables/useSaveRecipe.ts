import { useMutation, useQueryClient } from '@tanstack/vue-query'
import { computed } from 'vue'

import { toApiError, type ApiError } from '@/shared/api/errors'

import { recipeKeys } from '../constants'
import { toFormField, toRecipeBody, toRecipePatch } from '../schemas/recipe-form.schema'
import { recipesService } from '../service'
import type { Recipe, RecipeFormValues } from '../types'
import type { RecipeFieldErrors } from './useRecipeForm'

/** What the page shows after a refused save. */
export interface RecipeFeedback {
  /** Message without a field (FORBIDDEN_ROLE, network, 5xx). */
  alert: string | null
  /** Errors by form field (Tech-spec 07 §7). */
  fields: RecipeFieldErrors
  /** The recipe is gone (404 on the edition). */
  gone: boolean
}

/** API error → fields of the form; a code without a known field goes to the alert. */
export function toRecipeFeedback(error: ApiError): RecipeFeedback {
  if (error.code === 'RECIPE_NOT_FOUND') return { alert: null, fields: {}, gone: true }
  const fields: RecipeFieldErrors = {}
  for (const [apiField, message] of Object.entries(error.fields)) {
    const field = toFormField(apiField)
    if (field && message) fields[field] ??= message
  }
  return { alert: Object.keys(fields).length > 0 ? null : error.message, fields, gone: false }
}

export type SaveResult = { recipe: Recipe } | { feedback: RecipeFeedback }

/**
 * Registration and edition of a recipe (Tech-spec 07 §9.5). After a save the recipes and the
 * inventory reload: a sub-recipe changes its semi-prepared item (Tech-spec 03).
 */
export function useSaveRecipe() {
  const queryClient = useQueryClient()
  const mutation = useMutation({ mutationFn: (run: () => Promise<Recipe>) => run(), gcTime: 0 })

  async function run(work: () => Promise<Recipe>): Promise<SaveResult> {
    try {
      const recipe = await mutation.mutateAsync(work)
      queryClient.setQueryData(recipeKeys.recipe(recipe.id), recipe)
      void queryClient.invalidateQueries({ queryKey: recipeKeys.all, refetchType: 'none' })
      void queryClient.invalidateQueries({ queryKey: ['inventory'] })
      return { recipe }
    } catch (error) {
      return { feedback: toRecipeFeedback(toApiError(error)) }
    } finally {
      mutation.reset()
    }
  }

  return {
    create: (values: RecipeFormValues) => run(() => recipesService.createRecipe(toRecipeBody(values))),
    update: (recipe: Recipe, values: RecipeFormValues) =>
      run(() => recipesService.updateRecipe(recipe.id, toRecipePatch(recipe, values))),
    /** "Reativar" of the inactive notice (Tech-spec 07 §9.1). */
    reactivate: (recipe: Recipe) => run(() => recipesService.setRecipeStatus(recipe.id, true)),
    isPending: computed(() => mutation.isPending.value),
  }
}
