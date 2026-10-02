import { useQuery } from '@tanstack/vue-query'

import { teamKeys } from '../constants'
import { teamService } from '../service'

/** Counters of the whole company: they do not change with the list filters (Team 01 §4.2). */
export function useTeamSummary() {
  return useQuery({ queryKey: teamKeys.summary, queryFn: () => teamService.getSummary() })
}
