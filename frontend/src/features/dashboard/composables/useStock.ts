import { stockSchema } from '../schemas/stock.schema'

import { useDashboardSection } from './useDashboardSection'

/** Today's position of the stock: no cycle, no filter. The alert strip (Dashboard 15) reads the same query. */
export function useStock() {
  return useDashboardSection('stock', stockSchema)
}
