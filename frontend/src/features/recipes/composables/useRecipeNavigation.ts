import { useRouter } from 'vue-router'

import { RECIPE_ROUTE_NAME } from '../route'
import { useRecipesApi } from './useRecipesApi'

export interface RecipeNotice {
  message: string
  tone: 'success' | 'danger'
}

// Handed from the page left to the next one. Not in history.state: router.back() carries none
let handed: RecipeNotice | null = null

export function handNotice(notice: RecipeNotice): void {
  handed = notice
}

/** The notice of the page left behind, once. */
export function takeNotice(): RecipeNotice | null {
  const notice = handed
  handed = null
  return notice
}

/** Back to the list or to the detail, keeping the filters of the list when it is the page behind. */
export function useRecipeNavigation() {
  const router = useRouter()
  const { overviewRouteName } = useRecipesApi()

  const isBehind = (path: string): boolean => {
    const back: unknown = history.state?.back
    return typeof back === 'string' && router.resolve(back).path === path
  }

  async function backToList(): Promise<void> {
    if (isBehind(router.resolve({ name: overviewRouteName }).path)) router.back()
    else await router.push({ name: overviewRouteName })
  }

  /** From the edition: the page of the recipe takes its place, so "back" does not return to the form. */
  async function backToDetail(recipeId: string): Promise<void> {
    const to = { name: RECIPE_ROUTE_NAME, params: { recipeId } }
    if (isBehind(router.resolve(to).path)) router.back()
    else await router.replace(to)
  }

  return { backToList, backToDetail }
}
