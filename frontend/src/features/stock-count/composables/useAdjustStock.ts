import { ref } from 'vue'

import { useStockAdjustment } from '@/shared/composables/useStockAdjustment'

import type { ResultItem } from '../types'
import { adjustmentRequest } from '../utils'

/**
 * "Ajustar estoque" of a completed count (decision 14; Stock-Count 14 §6.3): the movements panel opens
 * on this screen, filled, and the person confirms there. The count writes nothing: the adjustment is
 * the POST of the movements. After the write the screen says so and stays, for the next adjustment.
 */
export function useAdjustStock() {
  const { request } = useStockAdjustment()
  const notice = ref<string | null>(null)

  async function adjust(item: ResultItem, code: string): Promise<void> {
    const body = adjustmentRequest(item, code)
    if (!body) return
    notice.value = null
    const result = await request(body)
    if (result.status === 'created') notice.value = `Ajuste de ${item.item.name} registrado.`
  }

  return { adjust, notice }
}
