import { afterEach, describe, expect, it } from 'vitest'

import {
  isDeclaredLossAvailable,
  registerDeclaredLossHost,
  requestDeclaredLoss,
  useDeclaredLoss,
  type DeclaredLossRequest,
} from './useDeclaredLoss'

const DECLARE: DeclaredLossRequest = { mode: 'declare', item: { id: '3e4f5a6b-7c8d-4e9f-8a1b-2c3d4e5f6071', name: 'Tomate', unit: 'kg' } }

let unregister: (() => void) | undefined
afterEach(() => {
  unregister?.()
  unregister = undefined
})

describe('useDeclaredLoss (the bridge of the declared loss dialog, Transactions 20 · case 16)', () => {
  it('is unavailable without a host, and the request settles as not opened', async () => {
    expect(isDeclaredLossAvailable()).toBe(false)
    await expect(requestDeclaredLoss(DECLARE)).resolves.toEqual({ status: 'unavailable' })
  })

  it('hands the request to the host and settles with what the host reports', async () => {
    const host = registerDeclaredLossHost()
    unregister = host.unregister
    expect(useDeclaredLoss().available.value).toBe(true)

    const answer = requestDeclaredLoss(DECLARE)
    expect(host.pending.value).toEqual(DECLARE)
    host.settle({ status: 'saved' })

    await expect(answer).resolves.toEqual({ status: 'saved' })
    expect(host.pending.value).toBeNull()
  })

  it('cancels a request still open when another one comes, and when the host leaves', async () => {
    const host = registerDeclaredLossHost()
    const first = requestDeclaredLoss(DECLARE)
    const second = requestDeclaredLoss({ mode: 'declare' })
    await expect(first).resolves.toEqual({ status: 'cancelled' })

    host.unregister()
    await expect(second).resolves.toEqual({ status: 'cancelled' })
    expect(isDeclaredLossAvailable()).toBe(false)
  })
})
