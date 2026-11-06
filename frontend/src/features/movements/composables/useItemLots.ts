// The lots of the chosen semi-prepared item, read once per item (Transactions 14 D1): they serve
// the card of the lot, the local check and the "vence antes" warning. A typed code or a QR read
// is looked up by the API.
import { useQuery } from '@tanstack/vue-query'
import { computed, type Ref } from 'vue'

import { toApiError, type ApiError } from '@/shared/api/errors'

import { movementsService } from '../service'
import type { MovementLot } from '../types'

export function useItemLots(itemId: Ref<string | null>, enabled: Ref<boolean>) {
  return useQuery({
    queryKey: computed(() => ['inventory', 'movements', 'item-lots', itemId.value] as const),
    queryFn: () => movementsService.listItemLots(itemId.value!),
    enabled: computed(() => enabled.value && itemId.value !== null),
  })
}

export async function findLot(by: { code: string } | { id: string }): Promise<{ lot: MovementLot } | { error: ApiError }> {
  try {
    const lot = 'code' in by ? await movementsService.getLotByCode(by.code) : await movementsService.getLot(by.id)
    return { lot }
  } catch (error) {
    return { error: toApiError(error) }
  }
}
