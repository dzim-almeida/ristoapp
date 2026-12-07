import { ref, type Ref } from 'vue'

import { useDashboardSection } from './useDashboardSection'
import { financialSchema } from '../schemas/financial.schema'

/**
 * The financial answer: the top cards, the CMV card and the losses card come from the same answer.
 * Each card's cycle is a filter of its own (decision 121); keepPrevious because the answer holds
 * cards the filter does not change (Dashboard 07 §6).
 */
export function useFinancial(query: Ref<Record<string, string | undefined>> = ref({})) {
  return useDashboardSection('financial', financialSchema, query, { keepPrevious: true })
}
