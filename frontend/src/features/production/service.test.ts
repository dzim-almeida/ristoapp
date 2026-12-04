import MockAdapter from 'axios-mock-adapter'
import { afterEach, beforeEach, describe, expect, it } from 'vitest'

import { http } from '@/shared/api/client'
import { configureSession } from '@/shared/api/session'

import { expiryAlert, labelUse, LOT, LOT_FOR_COOK, LOT_ID, lotCookItem, lotItem, page } from './fixtures'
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

describe('productionService readings and expiry alerts (Production 21)', () => {
  it('gives a reading back with the password and returns the reading', async () => {
    const use = labelUse({ remaining_quantity: '0.000', returned_quantity: '0.500' })
    mock.onPost(`/inventory/label-uses/${use.id}/return`).reply(200, { success: true, data: { use, corrected_lot: null } })

    const answer = await productionService.returnLabelUse(use.id, { password: 'secret-123', justification: 'Voltou para a geladeira' })

    expect(JSON.parse(mock.history.post[0]!.data)).toEqual({ password: 'secret-123', justification: 'Voltou para a geladeira' })
    expect(answer).toEqual(use)
  })

  it('lists the alerts and marks one as seen', async () => {
    mock.onGet('/production/expiry-alerts').reply(200, { success: true, data: [expiryAlert()] })
    mock.onPost(`/production/expiry-alerts/${expiryAlert().use_id}/seen`).reply(204)

    expect(await productionService.listExpiryAlerts()).toEqual([expiryAlert()])
    await productionService.markExpiryAlertSeen(expiryAlert().use_id)

    expect(mock.history.post[0]!.url).toBe(`/production/expiry-alerts/${expiryAlert().use_id}/seen`)
  })
})
