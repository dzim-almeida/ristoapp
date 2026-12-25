import { useMutation, useQueryClient } from '@tanstack/vue-query'
import { ref } from 'vue'

import { toApiError } from '@/shared/api/errors'
import { formatDecimal } from '@/shared/utils/decimal'

import { COST_ADJUSTMENT_SAVE_ERROR, inventoryKeys, UNIT_LABELS } from '../constants'
import type { CostAdjustmentPayload } from '../schemas/cost-adjustment.schema'
import { inventoryService } from '../service'
import type { Item } from '../types'
import { useItemCache } from './useItem'

/** `outcome`: it ended, the dialog closes (null: nothing to say). `error`: it stays open. `fields`: under a field. */
export type CostAdjustmentResult =
  | { outcome: { notice: string; tone: 'success' | 'danger' } | null }
  | { error: string }
  | { fields: { unitCost?: string; unit?: string; reason?: string } }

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
      case 'UNIT_NOT_ALLOWED': // the item changed quantity in another tab
        await cache.refresh(item.id)
        return { fields: { unit: api.message } }
      case 'VALIDATION_ERROR': {
        const fields = { unitCost: api.fields.unit_cost, unit: api.fields.unit, reason: api.fields.reason }
        return fields.unitCost || fields.unit || fields.reason ? { fields } : { error: api.message }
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
      // What was typed: average_cost comes back rounded per the item's own unit
      const cost = `R$ ${formatDecimal(body.unit_cost, { minPlaces: 2, maxPlaces: 4 })} / ${UNIT_LABELS[body.unit]}`
      return { outcome: { notice: `Custo médio ajustado para ${cost}.`, tone: 'success' } }
    } catch (error) {
      return await handle(item, error)
    } finally {
      busy.value = false
    }
  }

  return { submit, busy }
}
