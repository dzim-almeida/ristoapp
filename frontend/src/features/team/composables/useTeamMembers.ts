import { keepPreviousData, useQuery } from '@tanstack/vue-query'
import { computed, type Ref } from 'vue'

import { teamKeys } from '../constants'
import { teamService } from '../service'
import type { TeamFilters } from '../types'

/**
 * Page of the team list. keepPreviousData: changing the page or a filter keeps the
 * current rows (busy) until the new ones arrive, instead of flashing the skeleton.
 */
export function useTeamMembers(filters: Ref<TeamFilters>) {
  return useQuery({
    queryKey: computed(() => teamKeys.members(filters.value)),
    queryFn: () => teamService.listMembers(filters.value),
    placeholderData: keepPreviousData,
  })
}
