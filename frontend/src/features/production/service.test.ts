import MockAdapter from 'axios-mock-adapter'
import { afterEach, beforeEach, describe, expect, it } from 'vitest'

import { http } from '@/shared/api/client'
import { configureSession } from '@/shared/api/session'

import { labelUse, LOT, LOT_FOR_COOK, LOT_ID, lotCookItem, lotItem, page } from './fixtures'
import { readLotsQuery } from './schemas/lots-filters.schema'
import { isManagerLot } from './utils'
import { productionService } from './service'

const mock = new MockAdapter(http)

beforeEach(() => {
  configureSession({
    getAccessToken: () => null,
    refreshSession: () => Promise.reject(new Error('no refresh in these tests')),
    onSessionExpired: () => {},
  })
})

afterEach(() => {
  mock.reset()
})

describe('productionService lots (Production 21)', () => {
  it('reads the lot of the admin and the lot of the cook, and tells them apart', async () => {
    // Production 21 · case 3
    mock.onGet(`/inventory/lots/${LOT_ID}`).replyOnce(200, { success: true, data: LOT })
    mock.onGet(`/inventory/lots/${LOT_ID}`).replyOnce(200, { success: true, data: LOT_FOR_COOK })

    const manager = await productionService.getLot(LOT_ID)
    const cook = await productionService.getLot(LOT_ID)

    expect(isManagerLot(manager)).toBe(true)
    expect(isManagerLot(cook)).toBe(false)
  })

  it('reads the rows of the list of both roles', async () => {
    mock.onGet('/inventory/lots').reply(200, { success: true, ...page([lotItem(), lotCookItem()]) })

    const rows = await productionService.listLots(readLotsQuery({}))

    expect(rows.data.map((row) => isManagerLot(row))).toEqual([true, false])
  })

  it('reads the readings of a lot in a single page of 100', async () => {
    mock.onGet(`/inventory/lots/${LOT_ID}/label-uses`).reply(200, { success: true, ...page([labelUse()]) })

    const uses = await productionService.listLotLabelUses(LOT_ID)

    expect(mock.history.get[0]!.params).toEqual({ page: 1, page_size: 100 })
    expect(uses).toEqual([labelUse()])
  })
})

describe('productionService losses, discards and the reversal of a reading (Production 23)', () => {
  it('reverses a reading with the password and the reason, and returns the reading', async () => {
    const use = labelUse({ reversed: true, can_reverse: false })
    mock.onPost(`/inventory/label-uses/${use.id}/reversal`).reply(201, { success: true, data: use })

    const answer = await productionService.reverseReading(use.id, { password: 'secret-123', reason: 'Leitura feita por engano' })

    expect(JSON.parse(mock.history.post[0]!.data)).toEqual({ password: 'secret-123', reason: 'Leitura feita por engano' })
    expect(answer).toEqual(use)
  })

  it('discards an expired lot with its justification', async () => {
    mock.onPost(`/inventory/lots/${LOT_ID}/discard`).reply(200, { success: true, data: LOT })

    await productionService.discardLot(LOT_ID, { justification: 'Venceu na geladeira' })

    expect(JSON.parse(mock.history.post[0]!.data)).toEqual({ justification: 'Venceu na geladeira' })
  })

  it('registers the loss of a lot with the portions, the cause and the justification', async () => {
    mock.onPost(`/inventory/lots/${LOT_ID}/losses`).reply(200, { success: true, data: LOT })

    await productionService.registerLotLoss(LOT_ID, { cause: 'spoiled', justification: 'Azedou na geladeira', portion_numbers: [2, 3] })

    expect(JSON.parse(mock.history.post[0]!.data)).toEqual({ cause: 'spoiled', justification: 'Azedou na geladeira', portion_numbers: [2, 3] })
  })

  it('sends the operator with the body of a device loss, for the PIN (Production 19)', async () => {
    mock.onPost(`/inventory/lots/${LOT_ID}/losses`).reply(200, { success: true, data: LOT })

    await productionService.registerLotLoss(LOT_ID, { cause: 'other', justification: 'Caiu no chão da cozinha' }, { operator_id: 'op-1', pin: '1234' } as never)

    expect(JSON.parse(mock.history.post[0]!.data)).toEqual({ cause: 'other', justification: 'Caiu no chão da cozinha', operator_id: 'op-1', pin: '1234' })
  })
})
