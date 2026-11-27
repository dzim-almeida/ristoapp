import { afterEach, describe, expect, it } from 'vitest'

import {
  isStockAdjustmentAvailable,
  registerStockAdjustmentHost,
  requestStockAdjustment,
  useStockAdjustment,
  type StockAdjustmentRequest,
} from './useStockAdjustment'

const REQUEST: StockAdjustmentRequest = {
  itemId: '3e4f5a6b-7c8d-4e9f-8a1b-2c3d4e5f6071',
  direction: 'decrease',
  quantity: '4',
  reason: 'Contagem CT-0031',
}

let unregister: (() => void) | undefined
afterEach(() => {
  unregister?.()
  unregister = undefined
})

describe('useStockAdjustment (the bridge of the stock adjustment panel)', () => {
  it('is unavailable without a host, and the request settles as not opened', async () => {
    expect(isStockAdjustmentAvailable()).toBe(false)
    await expect(requestStockAdjustment(REQUEST)).resolves.toEqual({ status: 'unavailable' })
  })

  it('hands the request to the host and settles with what the host reports', async () => {
    const seen: StockAdjustmentRequest[] = []
    const host = registerStockAdjustmentHost()
    unregister = host.unregister
    expect(isStockAdjustmentAvailable()).toBe(true)
    expect(useStockAdjustment().available.value).toBe(true)

    const created = requestStockAdjustment(REQUEST)
    seen.push(host.pending.value!)
    host.settle({ status: 'created' })
    await expect(created).resolves.toEqual({ status: 'created' })
    expect(seen).toEqual([REQUEST])
    expect(host.pending.value).toBeNull()

    const cancelled = requestStockAdjustment({ ...REQUEST, direction: 'increase' })
    host.settle({ status: 'cancelled' })
    await expect(cancelled).resolves.toEqual({ status: 'cancelled' })
  })

  it('cancels a request still open when another one comes, and when the host leaves', async () => {
    const host = registerStockAdjustmentHost()
    const first = requestStockAdjustment(REQUEST)
    const second = requestStockAdjustment({ ...REQUEST, quantity: '2' })
    await expect(first).resolves.toEqual({ status: 'cancelled' })
    expect(host.pending.value?.quantity).toBe('2')

    host.unregister()
    await expect(second).resolves.toEqual({ status: 'cancelled' })
    expect(isStockAdjustmentAvailable()).toBe(false)
  })
})
