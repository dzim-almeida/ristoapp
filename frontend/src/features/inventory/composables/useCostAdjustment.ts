import { useMutation, useQueryClient } from '@tanstack/vue-query'
import { ref } from 'vue'

import { toApiError } from '@/shared/api/errors'

import { COST_ADJUSTMENT_SAVE_ERROR, inventoryKeys } from '../constants'
import type { CostAdjustmentPayload } from '../schemas/cost-adjustment.schema'
import { inventoryService } from '../service'
import type { Item } from '../types'
import { formatUnitCost } from '../utils'
import { useItemCache } from './useItem'

/** `outcome`: it ended, the dialog closes (null: nothing to say). `error`: it stays open. `fields`: under a field. */
export type CostAdjustmentResult =
  | { outcome: { notice: string; tone: 'success' | 'danger' } | null }
  | { error: string }
  | { fields: { unitCost?: string; reason?: string } }

// The movements list sits under 'inventory' too (movements feature, D1)
const MOVEMENTS_KEY = [...inventoryKeys.all, 'movements'] as const

/** "Ajustar custo médio" of the item detail (Inventory 61 §6.3). */
export function useCostAdjustment() {
  const queryClient = useQueryClient()
  const cache = useItemCache()
  const busy = ref(false)
  const mutation = useMutation({
    mutationFn: ({ itemId, body }: { itemId: string; body: CostAdjustmentPayload }) => inventoryService.adjustCost(itemId, body),
    gcTime: 0,
  })

  async function handle(item: Item, error: unknown): Promise<CostAdjustmentResult> {
    const api = toApiError(error)
    switch (api.code) {
      case 'FORBIDDEN_ROLE':
        return (await cache.lostTheRole()) ? { outcome: null } : { error: api.message }
      case 'ITEM_NOT_FOUND':
        await cache.refresh(item.id) // the page turns into "Insumo não encontrado"
        return { outcome: null }
      case 'ITEM_INACTIVE':
      case 'SEMI_PREPARED_MANAGED_BY_RECIPE':
        await cache.refresh(item.id)
        return { outcome: { notice: api.message, tone: 'danger' } }
      case 'VALIDATION_ERROR': {
        const fields = { unitCost: api.fields.unit_cost, reason: api.fields.reason }
        return fields.unitCost || fields.reason ? { fields } : { error: api.message }
      }
      default:
        return { error: COST_ADJUSTMENT_SAVE_ERROR }
    }
  }

  async function submit(item: Item, body: CostAdjustmentPayload): Promise<CostAdjustmentResult> {
    if (busy.value) return { outcome: null } // one at a time
    busy.value = true
    try {
      const updated = await mutation.mutateAsync({ itemId: item.id, body })
      cache.apply(updated)
      void queryClient.invalidateQueries({ queryKey: MOVEMENTS_KEY })
      const cost = formatUnitCost(updated.average_cost, updated.unit)
      return { outcome: { notice: `Custo médio ajustado para ${cost}.`, tone: 'success' } }
    } catch (error) {
      return await handle(item, error)
    } finally {
      busy.value = false
    }
  }

  return { submit, busy }
}
