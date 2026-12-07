import { ref, type Ref } from 'vue'

import { purchasesPendingSchema } from '../schemas/purchases-pending.schema'

import { useDashboardSection } from './useDashboardSection'

/** The purchases follow the cycle chosen on their card; the pendings are today's (keepPrevious, Dashboard 08 §6). */
export function usePurchasesPending(query: Ref<Record<string, string | undefined>> = ref({})) {
  return useDashboardSection('purchases-pending', purchasesPendingSchema, query, { keepPrevious: true })
}
