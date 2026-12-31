import { flushPromises } from '@vue/test-utils'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { effectScope, ref, type EffectScope } from 'vue'

import { ApiError } from '@/shared/api/errors'

import { stockCountService } from '../service'
import { BOX_12, executionItem, SEMI_ITEM } from '../test-support/fixtures'
import type { ExecutionItem } from '../types'
import type { KeypadKey } from '../utils'
import { useMeasureSession, type MeasureSession } from './useMeasureSession'
import { createSaveTracker } from './useSaveTracker'

const ID = 'b5c6d7e8-f9a0-4b1c-8d2e-3f4a5b6c7d8e'
const uuid = (n: number) => `00000000-0000-4000-8000-00000000000${n}`
/** A pending item of `un` with a box of 12. */
const beer = (n: number, overrides: Partial<ExecutionItem> = {}): ExecutionItem =>
  executionItem({ id: uuid(n), position: n, status: 'pending', version: 1, measurements: [], total: null, item: { ...executionItem().item, name: `Bebida ${n}` }, ...overrides })
const semiPending = { ...SEMI_ITEM, position: 9, status: 'pending' as const, labels_read: 0, version: 1 }

let scope: EffectScope
let changed = 0

function start(list: ExecutionItem[]) {
  const source = ref(list)
  const tracker = createSaveTracker()
  scope = effectScope()
  const session = scope.run(() => useMeasureSession(ref(ID), source, { onSaved: () => {}, onExecutionChanged: () => (changed += 1), tracker }))!
  session.measurePending()
  return { session, source, tracker }
}
/** The server of these tests: it answers the version after the one sent, counted. */
function server(list: ExecutionItem[]) {
  return vi.spyOn(stockCountService, 'saveMeasurements').mockImplementation(async (_id, itemId, body) => ({
    ...list.find((item) => item.id === itemId)!,
    status: 'counted',
    version: body.version + 1,
    total: '1.000',
    measurements: body.measurements.map((part, index) => ({
      ...executionItem().measurements[0]!,
      position: index,
      quantity: part.quantity,
      unit: 'unit' in part ? part.unit : null,
      package: 'package_id' in part ? { id: part.package_id, name: 'Caixa' } : null,
    })),
  }))
}
const type = (session: MeasureSession, keys: string) => [...keys].forEach((key) => session.press(key as KeypadKey))
const name = (session: MeasureSession) => session.item.value?.item.name

beforeEach(() => (changed = 0))
afterEach(() => {
  scope.stop()
  vi.restoreAllMocks()
})

describe('useMeasureSession', () => {
  it('starts at the first pending item, without the excluded ones, and moves on without waiting for the save', async () => {
    // Stock-Count 70 · case 06
    const list = [beer(1, { status: 'counted', total: '5.000' }), beer(2, { status: 'excluded' }), beer(3), beer(4)]
    let answer!: (item: ExecutionItem) => void
    const save = vi.spyOn(stockCountService, 'saveMeasurements').mockImplementation(() => new Promise((resolve) => (answer = resolve)))
    const { session, tracker } = start(list)

    expect(name(session)).toBe('Bebida 3')
    expect([session.index.value + 1, session.queue.value.length]).toEqual([2, 3])
    expect(session.canAdvance.value).toBe(false)
    session.next()
    expect(name(session)).toBe('Bebida 3')

    type(session, '12')
    expect(save).not.toHaveBeenCalled()
    expect(tracker.blocking.value).toBe(true)
    session.next()
    expect(name(session)).toBe('Bebida 4')
    expect(save).toHaveBeenCalledWith(ID, uuid(3), { version: 1, measurements: [{ quantity: '12', unit: 'un' }] })
    expect(tracker.indicator.value).toBe('saving')
    expect(session.countedCount.value).toBe(2)

    answer(beer(3, { status: 'counted', version: 2, total: '12.000' }))
    await flushPromises()
    expect(tracker.blocking.value).toBe(false)
    expect(session.pendingItems.value.map((item) => item.id)).toEqual([uuid(4)])
  })

  it('counts a typed zero, and never a blank one', () => {
    // Stock-Count 70 · case 06
    const save = server([beer(1)])
    const { session } = start([beer(1)])
    type(session, '5')
    session.press('backspace')
    expect(session.canAdvance.value).toBe(false)
    type(session, '0')
    session.next()
    expect(save).toHaveBeenCalledWith(ID, uuid(1), { version: 1, measurements: [{ quantity: '0', unit: 'un' }] })
    expect(session.finished.value).toBe(true)
  })

  it('"Pular" sends nothing of what was typed, and the skipped items come back at the end', async () => {
    // Stock-Count 70 · case 07
    const list = [beer(1), beer(2), beer(3)]
    const save = server(list)
    const { session, tracker } = start(list)
    type(session, '7')
    session.skip()
    expect(save).not.toHaveBeenCalled()
    expect(tracker.blocking.value).toBe(false)
    expect(name(session)).toBe('Bebida 2')
    session.skip()
    type(session, '3')
    session.next()
    expect(session.finished.value).toBe(true)
    expect(session.skipped.value.size).toBe(2)
    expect(session.pendingItems.value).toHaveLength(2)

    session.measurePending()
    expect(name(session)).toBe('Bebida 1')
    expect(session.part.value.text).toBe('')
    type(session, '1')
    session.next()
    expect(name(session)).toBe('Bebida 2')
    type(session, '1')
    session.next()
    await flushPromises()
    expect(session.finished.value).toBe(true)
    expect(session.pendingItems.value).toHaveLength(0)
    expect(save).toHaveBeenCalledTimes(3)
  })

  it('goes back to the item before, with its value, and returns to the pending ones', async () => {
    // Stock-Count 70 · case 06
    const list = [beer(1), beer(2), beer(3)]
    const save = server(list)
    const { session } = start(list)
    type(session, '4')
    session.next()
    await flushPromises()
    type(session, '6')
    session.previous()
    expect(name(session)).toBe('Bebida 1')
    expect(session.part.value.text).toBe('4')
    // What was typed on the second one went out too
    expect(save).toHaveBeenLastCalledWith(ID, uuid(2), { version: 1, measurements: [{ quantity: '6', unit: 'un' }] })

    type(session, '9')
    expect(session.part.value.text).toBe('9')
    session.next()
    expect(save).toHaveBeenLastCalledWith(ID, uuid(1), { version: 2, measurements: [{ quantity: '9', unit: 'un' }] })
    expect(name(session)).toBe('Bebida 3')
  })

  it('adds parts of other units, edits and removes them, and leaves a blank one out', async () => {
    // Stock-Count 70 · case 08
    const save = server([beer(1)])
    const { session } = start([beer(1), beer(2)])
    expect(session.canAddPart.value).toBe(false)
    type(session, '3')
    session.choose({ unit: null, packageId: BOX_12.id })
    session.addPart()
    type(session, '2')
    session.addPart()
    session.next()
    expect(save).toHaveBeenCalledWith(ID, uuid(1), { version: 1, measurements: [{ quantity: '3', package_id: BOX_12.id }, { quantity: '2', unit: 'un' }] })
    await flushPromises()

    session.previous()
    expect(session.parts.value).toHaveLength(2)
    session.editPart(0)
    type(session, '4')
    session.removePart(1)
    session.next()
    expect(save).toHaveBeenLastCalledWith(ID, uuid(1), { version: 2, measurements: [{ quantity: '4', package_id: BOX_12.id }] })
  })

  it('does not send again an item only looked at', async () => {
    // Stock-Count 70 · case 06
    const list = [beer(1, { status: 'counted', total: '5.000', measurements: [{ ...executionItem().measurements[1]!, quantity: '5.000' }] })]
    const save = server(list)
    const { session } = start(list)
    expect(session.finished.value).toBe(true)
    session.review()
    expect(session.part.value.text).toBe('5')
    session.press('backspace')
    type(session, '5')
    session.next()
    expect(session.finished.value).toBe(true)
    expect(save).not.toHaveBeenCalled()
  })

  it('keeps an item that failed to save, tries again on request and when the connection is back', async () => {
    // Stock-Count 70 · case 09
    const list = [beer(1), beer(2)]
    const save = server(list).mockRejectedValueOnce(new ApiError(0, 'NETWORK_ERROR', 'x')).mockRejectedValueOnce(new ApiError(0, 'NETWORK_ERROR', 'x'))
    const { session, tracker } = start(list)
    type(session, '8')
    session.next()
    await flushPromises()
    expect(name(session)).toBe('Bebida 2')
    expect(session.attention.value.map((item) => item.id)).toEqual([uuid(1)])
    expect(tracker.blocking.value).toBe(true)

    session.visit(uuid(1))
    expect(session.problem.value).toBe('error')
    expect(session.part.value.text).toBe('8')
    session.next()
    await flushPromises()
    expect(save).toHaveBeenCalledTimes(2)
    expect(session.attention.value).toHaveLength(1)

    window.dispatchEvent(new Event('online'))
    await flushPromises()
    expect(save).toHaveBeenLastCalledWith(ID, uuid(1), { version: 1, measurements: [{ quantity: '8', unit: 'un' }] })
    expect(session.attention.value).toHaveLength(0)
    expect(tracker.blocking.value).toBe(false)
  })

  it('sends the draft when the app goes to the background', () => {
    // Stock-Count 70 · case 09
    const save = server([beer(1)])
    const { session } = start([beer(1)])
    type(session, '5')
    vi.spyOn(document, 'visibilityState', 'get').mockReturnValue('hidden')
    document.dispatchEvent(new Event('visibilitychange'))
    expect(save).toHaveBeenCalledTimes(1)
    expect(name(session)).toBe('Bebida 1')
    expect(session.part.value.text).toBe('5')
  })

  it('asks to measure again when the stock moved, and the new value goes with the restart', async () => {
    // Stock-Count 70 · case 10
    const list = [beer(1), beer(2)]
    const save = server(list).mockRejectedValueOnce(new ApiError(409, 'ITEM_MOVED_WHILE_MEASURING', 'x'))
    const { session, tracker } = start(list)
    type(session, '8')
    session.next()
    await flushPromises()
    expect(session.attention.value).toHaveLength(1)
    expect(tracker.blocking.value).toBe(true)

    session.visit(uuid(1))
    expect(session.problem.value).toBe('moved')
    expect(session.locked.value).toBe(true)
    expect(session.canAdvance.value).toBe(false)
    await session.restart()
    await flushPromises()
    expect(session.locked.value).toBe(false)
    expect(session.part.value.text).toBe('')
    expect(session.pendingItems.value.map((item) => item.id)).toEqual([uuid(1), uuid(2)])
    type(session, '9')
    session.next()
    await flushPromises()
    expect(save).toHaveBeenLastCalledWith(ID, uuid(1), { version: 1, measurements: [{ quantity: '9', unit: 'un' }], restart: true })
    expect(tracker.blocking.value).toBe(false)
  })

  it('shows the value of now after a version conflict, and lets an excluded item go', async () => {
    // Stock-Count 70 · case 10
    const list = [beer(1), beer(2)]
    server(list).mockRejectedValueOnce(new ApiError(409, 'ITEM_VERSION_CONFLICT', 'x'))
    vi.spyOn(stockCountService, 'getExecutionItem').mockResolvedValue(
      beer(1, { status: 'counted', version: 5, total: '20.000', measurements: [{ ...executionItem().measurements[1]!, quantity: '20.000' }] }),
    )
    const { session, source } = start(list)
    type(session, '8')
    session.next()
    await flushPromises()
    session.visit(uuid(1))
    expect(session.problem.value).toBe('conflict')
    session.acknowledge()
    await flushPromises()
    expect(session.problem.value).toBeNull()
    expect(session.part.value.text).toBe('20')
    session.next()

    source.value = [source.value[0]!, beer(2, { status: 'excluded', version: 2 })]
    expect(name(session)).toBe('Bebida 2')
    expect(session.locked.value).toBe(true)
    expect(session.canAdvance.value).toBe(true)
    session.next()
    expect(session.finished.value).toBe(true)
    expect(session.queue.value).toHaveLength(1)
  })

  it('tells the screen when the group is not of this person any more', async () => {
    // Stock-Count 70 · case 10
    server([beer(1)]).mockRejectedValueOnce(new ApiError(403, 'CARD_NOT_YOURS', 'Este grupo é de outra pessoa.'))
    const { session } = start([beer(1)])
    type(session, '8')
    session.next()
    await flushPromises()
    expect(changed).toBe(1)
    expect(session.attention.value).toHaveLength(1)
  })

  it('concludes a semi-prepared item by its labels, by "Não há etiquetas" or by a quantity with no label', async () => {
    // Stock-Count 70 · case 11
    const save = server([semiPending])
    const { session, source } = start([semiPending])
    expect(session.canAdvance.value).toBe(false)
    expect(session.canSayNoLabels.value).toBe(true)
    expect(session.canAddPart.value).toBe(false)

    session.noLabels()
    await flushPromises()
    expect(save).toHaveBeenLastCalledWith(ID, semiPending.id, { version: 1, measurements: [] })
    expect(session.finished.value).toBe(true)

    session.review()
    type(session, '1,5')
    session.next()
    await flushPromises()
    expect(save).toHaveBeenLastCalledWith(ID, semiPending.id, { version: 2, measurements: [{ quantity: '1.5', unit: 'kg' }] })

    // Erased: nothing without a label any more
    session.review()
    session.press('backspace')
    session.press('backspace')
    session.press('backspace')
    session.next()
    await flushPromises()
    expect(save).toHaveBeenLastCalledWith(ID, semiPending.id, { version: 3, measurements: [] })

    scope.stop()
    const again = start([semiPending])
    again.source.value = [{ ...semiPending, status: 'counted', labels_read: 2, version: 3 }]
    expect(again.session.canAdvance.value).toBe(true)
    expect(source.value).toHaveLength(1)
  })

  it('tries "Não há etiquetas" again the same way after a failure', async () => {
    // Stock-Count 70 · case 11
    const save = server([semiPending]).mockRejectedValueOnce(new ApiError(0, 'NETWORK_ERROR', 'x'))
    const { session, tracker } = start([semiPending])
    session.noLabels()
    await flushPromises()
    expect(session.attention.value).toHaveLength(1)
    session.retry(semiPending.id)
    await flushPromises()
    expect(save).toHaveBeenCalledTimes(2)
    expect(save).toHaveBeenLastCalledWith(ID, semiPending.id, { version: 1, measurements: [] })
    expect(tracker.blocking.value).toBe(false)
  })
})
