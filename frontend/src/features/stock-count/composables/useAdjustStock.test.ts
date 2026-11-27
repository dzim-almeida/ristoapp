import { afterEach, describe, expect, it } from 'vitest'

import { registerStockAdjustmentHost } from '@/shared/composables/useStockAdjustment'

import { RESULT_ITEMS } from '../fixtures'
import { useAdjustStock } from './useAdjustStock'

let unregister: (() => void) | undefined
afterEach(() => unregister?.())

describe('useAdjustStock (Stock-Count 14 · case 15)', () => {
  it('asks the panel for the item and says so after the write', async () => {
    const host = registerStockAdjustmentHost()
    unregister = host.unregister
    const { adjust, notice } = useAdjustStock()

    const done = adjust(RESULT_ITEMS[0]!, 'CT-0031')
    expect(host.pending.value).toEqual({ itemId: RESULT_ITEMS[0]!.item.id, direction: 'decrease', quantity: '7', reason: 'Contagem CT-0031' })
    host.settle({ status: 'created' })
    await done

    expect(notice.value).toBe(`Ajuste de ${RESULT_ITEMS[0]!.item.name} registrado.`)
  })

  it('says nothing when the panel closes without the write', async () => {
    const host = registerStockAdjustmentHost()
    unregister = host.unregister
    const { adjust, notice } = useAdjustStock()

    const done = adjust(RESULT_ITEMS[0]!, 'CT-0031')
    host.settle({ status: 'cancelled' })
    await done

    expect(notice.value).toBeNull()
  })
})
