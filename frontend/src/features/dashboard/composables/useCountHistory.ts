import { countHistorySchema } from '../schemas/history.schema'

import { useDashboardSection } from './useDashboardSection'

/** The evolution by closed cycle, without a cycle filter (decision 121): it reloads by staleTime only. */
export function useCountHistory() {
  return useDashboardSection('count-history', countHistorySchema)
}
