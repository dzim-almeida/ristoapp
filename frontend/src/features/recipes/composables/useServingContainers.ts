import { useQuery } from '@tanstack/vue-query'
import { computed, type Ref } from 'vue'

import { recipeKeys } from '../constants'
import { recipesService } from '../service'

/** Serving containers already used by the company, as suggestions (decision 24). */
export function useServingContainers(enabled: Ref<boolean>) {
  return useQuery({
    queryKey: recipeKeys.servingContainers,
    queryFn: () => recipesService.listServingContainers(),
    enabled: computed(() => enabled.value),
    staleTime: 60_000,
  })
}
