import { useQuery } from '@tanstack/vue-query'
import { computed, type Ref } from 'vue'

import { stockCountKeys } from '../constants'
import { stockCountService } from '../service'

/** One routine (RoutineOut); off while there is no id (the create screen). */
export function useRoutine(id: Ref<string | null>) {
  return useQuery({
    queryKey: computed(() => stockCountKeys.routine(id.value ?? '')),
    queryFn: () => stockCountService.getRoutine(id.value!),
    enabled: computed(() => id.value !== null),
    retry: false,
  })
}
