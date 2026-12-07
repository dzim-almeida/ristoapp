import { productionCountSchema } from '../schemas/production-count.schema'

import { useDashboardSection } from './useDashboardSection'

/** Production and count of the last closed cycle; no filter (decision 121). */
export function useProductionCount() {
  return useDashboardSection('production-count', productionCountSchema)
}
