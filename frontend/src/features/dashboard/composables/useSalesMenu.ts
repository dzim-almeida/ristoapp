import { ref, type Ref } from 'vue'

import { salesMenuSchema } from '../schemas/sales-menu.schema'

import { useDashboardSection } from './useDashboardSection'

/**
 * The sales and menu answer. The category filters only the ranking, and the card that shows the
 * ranking waits for its own answer (keepPrevious, Dashboard 10 D2).
 */
export function useSalesMenu(query: Ref<Record<string, string | undefined>> = ref({})) {
  return useDashboardSection('sales-menu', salesMenuSchema, query, { keepPrevious: true })
}
