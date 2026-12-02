import { keepPreviousData, useQuery } from '@tanstack/vue-query'
import { computed, ref, type Ref } from 'vue'

import { settingsKeys } from '../constants'
import { settingsService } from '../service'
import type { HistoryKind } from '../types'

/** One page of a history, fetched only while the dialog is open (Settings 05 §4.5). */
export function useChangeHistory(kind: HistoryKind, open: Ref<boolean>) {
  const page = ref(1)
  const history = useQuery({
    queryKey: computed(() => settingsKeys.history(kind, page.value)),
    queryFn: () => settingsService.listHistory(kind, page.value),
    enabled: open,
    placeholderData: keepPreviousData,
  })
  return { page, history }
}
