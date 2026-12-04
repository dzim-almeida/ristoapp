import { afterEach, describe, expect, it, vi } from 'vitest'

import { deviceHttp } from '@/shared/api/device'

import { deviceMovementsService } from './service'

const COOK = '0f9a6c1e-7b2d-4e8f-9a3c-5d6e7f8a9b0c'
const LOSS = '2f9a6c1e-7b2d-4e8f-9a3c-5d6e7f8a9b0c'
const ITEM = '3f9a6c1e-7b2d-4e8f-9a3c-5d6e7f8a9b0c'
const SAVED = { id: LOSS, item: { id: ITEM, name: 'Filé mignon', unit: 'kg' }, quantity: '1.500', unit: 'kg' }
const META = { page: 1, page_size: 50, total_items: 0, total_pages: 0 }

afterEach(() => vi.restoreAllMocks())

describe('deviceMovementsService (Operational 10 §10)', () => {
  it('reads the kitchen movements of one cook', async () => {
    const get = vi.spyOn(deviceHttp, 'get').mockResolvedValue({ data: { success: true, data: [], meta: META } })
    await deviceMovementsService.listKitchenMovements({ actorName: 'Ana Souza', page: 2 })
    expect(get).toHaveBeenCalledWith('/inventory/kitchen-movements', { params: { page: 2, page_size: 50, actor_name: 'Ana Souza' } })
  })

  it('declares, corrects and cancels with the PIN in the body', async () => {
    const identity = { operator_id: COOK, pin: '1234' }
    const payload = { quantity: '1.500', unit: 'kg' as const, cause: 'spoiled' as const, occurred_at: '2026-12-04T10:00:00-03:00' }
    const post = vi.spyOn(deviceHttp, 'post').mockResolvedValue({ data: { success: true, data: SAVED } })
    const patch = vi.spyOn(deviceHttp, 'patch').mockResolvedValue({ data: { success: true, data: SAVED } })

    await deviceMovementsService.declareLoss({ ...payload, item_id: ITEM }, identity)
    expect(post).toHaveBeenCalledWith('/inventory/declared-losses', { ...payload, item_id: ITEM, ...identity })

    await deviceMovementsService.updateLoss(LOSS, payload, identity)
    expect(patch).toHaveBeenCalledWith(`/inventory/declared-losses/${LOSS}`, { ...payload, ...identity })

    await deviceMovementsService.cancelLoss(LOSS, identity)
    expect(post).toHaveBeenLastCalledWith(`/inventory/declared-losses/${LOSS}/cancellation`, identity)
  })
})
