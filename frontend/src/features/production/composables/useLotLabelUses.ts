// The readings of a lot (Production 21 D6): the newest one of each label is its "Última leitura".
// The app only: the device has no such route (Operational 10 reads through the batch).
import { useQuery } from '@tanstack/vue-query'
import { computed, type Ref } from 'vue'

import { lotKeys } from '../constants'
import type { LabelUse } from '../types'
import { useProductionApi } from './useProductionApi'

/** The newest reading of each portion number. */
export function lastUseByPortion(uses: LabelUse[]): Map<number, LabelUse> {
  const last = new Map<number, LabelUse>()
  for (const use of uses) {
    const current = last.get(use.portion_number)
    if (!current || new Date(use.used_at) > new Date(current.used_at)) last.set(use.portion_number, use)
  }
  return last
}

export function useLotLabelUses(lotId: Ref<string>, enabled: Ref<boolean>) {
  const { api, key, device } = useProductionApi()
  const query = useQuery({
    queryKey: computed(() => key(lotKeys.labelUses(lotId.value))),
    queryFn: () => api.listLotLabelUses(lotId.value),
    enabled: computed(() => enabled.value && !device),
  })
  return { lastUses: computed(() => lastUseByPortion(query.data.value ?? [])), refetch: () => query.refetch() }
}
