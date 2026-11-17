import { useQuery } from '@tanstack/vue-query'

import { productionKeys } from '../constants'
import { useProductionApi } from './useProductionApi'

/** Active recipe categories for the category filter, from the API. */
export function useCategoryOptions() {
  const { api, key } = useProductionApi()
  return useQuery({ queryKey: key(productionKeys.categoryOptions), queryFn: () => api.listCategoryOptions() })
}
