import { afterEach, describe, expect, it, vi } from 'vitest'

import { deviceHttp } from '@/shared/api/device'

import { LOT_ID, labelInfo, labelUse, ok } from '../label-reading.fixtures'
import { deviceInventoryService } from './service'

const COOK = '0f9a6c1e-7b2d-4e8f-9a3c-5d6e7f8a9b0c'

afterEach(() => vi.restoreAllMocks())

describe('deviceInventoryService (Operational 10 §10)', () => {
  it('reads a label through the device routes', async () => {
    const get = vi.spyOn(deviceHttp, 'get').mockResolvedValue({ data: ok(labelInfo()) })
    await deviceInventoryService.getLabel(LOT_ID, 4)
    expect(get).toHaveBeenCalledWith('/inventory/labels', { params: { lot_id: LOT_ID, portion_number: 4 } })
  })

  it('posts the batch and reads its results', async () => {
    const use = labelUse()
    const post = vi.spyOn(deviceHttp, 'post').mockResolvedValue({ data: ok({ results: [{ kind: 'use', use, corrected_lot: null, portion: null }] }) })
    const payload = { operator_id: COOK, pin: '1234', operations: [{ kind: 'use' as const, lot_id: LOT_ID, portion_number: 4 }] }

    const batch = await deviceInventoryService.labelBatch(payload)

    expect(post).toHaveBeenCalledWith('/labels/batch', payload)
    expect(batch.results[0]!.use.id).toBe(use.id)
  })

  it('discards with who confirms', async () => {
    const post = vi.spyOn(deviceHttp, 'post').mockResolvedValue({ data: ok({}) })
    await deviceInventoryService.discardLot(LOT_ID, { operator_id: COOK, pin: '1234' })
    expect(post).toHaveBeenCalledWith(`/inventory/lots/${LOT_ID}/discard`, { operator_id: COOK, pin: '1234' })
  })
})
