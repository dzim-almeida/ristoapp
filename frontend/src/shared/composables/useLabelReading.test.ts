import { afterEach, describe, expect, it } from 'vitest'

import {
  isLabelReadingAvailable,
  registerLabelReadingHost,
  requestLabelReading,
  useLabelReading,
  type LabelReadingRequest,
} from './useLabelReading'

const BY_IDS: LabelReadingRequest = { lotId: '3e4f5a6b-7c8d-4e9f-8a1b-2c3d4e5f6071', portionNumber: 3 }

let unregister: (() => void) | undefined
afterEach(() => {
  unregister?.()
  unregister = undefined
})

describe('useLabelReading (the bridge of the label reading dialog, Inventory 32 · cases 1 to 5)', () => {
  it('is unavailable without a host', async () => {
    // Case 1
    expect(isLabelReadingAvailable()).toBe(false)
    await expect(requestLabelReading(BY_IDS)).resolves.toEqual({ status: 'unavailable' })
  })

  it('hands the request to the host and settles with what the host reports', async () => {
    // Case 2
    const host = registerLabelReadingHost()
    unregister = host.unregister

    const answer = requestLabelReading(BY_IDS)
    expect(host.pending.value).toEqual({ request: BY_IDS })
    host.settle({ status: 'closed', changed: true })

    await expect(answer).resolves.toEqual({ status: 'closed', changed: true })
    expect(host.pending.value).toBeNull()
  })

  it('opens on the camera without a request', async () => {
    const host = registerLabelReadingHost()
    unregister = host.unregister

    void requestLabelReading()

    expect(host.pending.value).toEqual({ request: null })
  })

  it('closes an open request when another one comes', async () => {
    // Case 3
    const host = registerLabelReadingHost()
    unregister = host.unregister

    const first = requestLabelReading(BY_IDS)
    void requestLabelReading({ lotCode: 'OP-2026-084', portionLabel: 'Porção 3 de 10' })

    await expect(first).resolves.toEqual({ status: 'closed', changed: false })
    expect(host.pending.value?.request).toEqual({ lotCode: 'OP-2026-084', portionLabel: 'Porção 3 de 10' })
  })

  it('follows the register and the unregister, counting each host once', async () => {
    // Cases 4 and 5
    const first = registerLabelReadingHost()
    const second = registerLabelReadingHost()
    expect(useLabelReading().available.value).toBe(true)

    first.unregister()
    first.unregister()
    expect(isLabelReadingAvailable()).toBe(true)

    const answer = requestLabelReading(BY_IDS)
    second.unregister()
    expect(isLabelReadingAvailable()).toBe(false)
    await expect(answer).resolves.toEqual({ status: 'closed', changed: false })
  })
})
