import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { effectScope, ref } from 'vue'

import { ApiError } from '@/shared/api/errors'

import { BOX_12, executionItem, PENDING_ITEM, SEMI_ITEM } from '../test-support/fixtures'
import { stockCountService } from '../service'
import type { ExecutionItem } from '../types'
import { useMeasurementAutosave } from './useMeasurementAutosave'
import { createSaveTracker } from './useSaveTracker'

const EXECUTION_ID = 'b5c6d7e8-f9a0-4b1c-8d2e-3f4a5b6c7d8e'
const row = (quantity: string | null) => ({ quantity, unit: 'un' as const, packageId: null })
let saved: ExecutionItem[] = []
let changed = 0

function setup(start: ExecutionItem = executionItem()) {
  const item = ref(start)
  const tracker = createSaveTracker()
  const scope = effectScope()
  const api = scope.run(() =>
    useMeasurementAutosave(ref(EXECUTION_ID), item, {
      onSaved: (next) => {
        saved.push(next)
        item.value = next
      },
      onExecutionChanged: () => (changed += 1),
      tracker,
    }),
  )!
  return { api, item, tracker, scope }
}

const answer = (version: number, overrides: Partial<ExecutionItem> = {}) => executionItem({ version, ...overrides })

beforeEach(() => {
  vi.useFakeTimers()
  saved = []
  changed = 0
})

afterEach(() => {
  vi.useRealTimers()
  vi.restoreAllMocks()
})

describe('useMeasurementAutosave', () => {
  it('sends once, 600 ms after the last change', async () => {
    // Stock-Count 10 · case 07
    const save = vi.spyOn(stockCountService, 'saveMeasurements').mockResolvedValue(answer(4))
    const { api, tracker } = setup()

    api.edit([row('1')])
    await vi.advanceTimersByTimeAsync(100)
    api.edit([row('12')])
    await vi.advanceTimersByTimeAsync(100)
    api.edit([row('120')])
    await vi.advanceTimersByTimeAsync(599)
    expect(save).not.toHaveBeenCalled()
    expect(tracker.blocking.value).toBe(true)

    await vi.advanceTimersByTimeAsync(1)
    expect(save).toHaveBeenCalledTimes(1)
    expect(save).toHaveBeenCalledWith(EXECUTION_ID, executionItem().id, { version: 3, measurements: [{ quantity: '120', unit: 'un' }] })
    expect(api.state.value).toBe('saved')
    expect(tracker.indicator.value).toBe('saved')
  })

  it('sends nothing while a row is blank', async () => {
    // Stock-Count 10 · case 08
    const save = vi.spyOn(stockCountService, 'saveMeasurements')
    const { api } = setup(PENDING_ITEM)

    api.edit([{ quantity: null, unit: 'kg', packageId: null }])
    api.edit([{ quantity: '2', unit: 'kg', packageId: null }, { quantity: null, unit: 'kg', packageId: null }])
    await vi.advanceTimersByTimeAsync(2000)

    expect(save).not.toHaveBeenCalled()
    expect(api.state.value).toBe('dirty')
  })

  it('queues an edit made during a write and sends it with the new version', async () => {
    // Stock-Count 10 · case 09
    let resolve!: (item: ExecutionItem) => void
    const save = vi
      .spyOn(stockCountService, 'saveMeasurements')
      .mockImplementationOnce(() => new Promise((done) => (resolve = done)))
      .mockResolvedValueOnce(answer(5))
    const { api } = setup()

    api.edit([row('1')])
    await vi.advanceTimersByTimeAsync(600)
    expect(api.state.value).toBe('saving')
    api.edit([row('2')])
    await vi.advanceTimersByTimeAsync(600)
    api.edit([row('3')])
    await vi.advanceTimersByTimeAsync(600)
    expect(save).toHaveBeenCalledTimes(1)

    resolve(answer(4))
    await vi.advanceTimersByTimeAsync(0)
    expect(save).toHaveBeenCalledTimes(2)
    expect(save.mock.calls[1]![2]).toEqual({ version: 4, measurements: [{ quantity: '3', unit: 'un' }] })
    expect(api.state.value).toBe('saved')
  })

  it('drops the local edit on a version conflict and shows the current value after "Entendi"', async () => {
    // Stock-Count 10 · case 10
    vi.spyOn(stockCountService, 'saveMeasurements').mockRejectedValue(new ApiError(409, 'ITEM_VERSION_CONFLICT', 'x'))
    const fresh = answer(7, { measurements: [{ ...executionItem().measurements[1]!, quantity: '9.000' }], total: '9.000' })
    vi.spyOn(stockCountService, 'getExecutionItem').mockResolvedValue(fresh)
    const { api } = setup()

    api.edit([row('1')])
    await vi.advanceTimersByTimeAsync(600)
    expect(api.state.value).toBe('conflict')
    expect(saved).toEqual([fresh])

    api.acknowledge()
    expect(api.state.value).toBe('idle')
    expect(api.rows.value).toEqual([{ quantity: '9.000', unit: 'un', packageId: null }])
  })

  it('keeps the typed value on a network failure and sends what is on the screen again', async () => {
    // Stock-Count 10 · case 11
    const save = vi.spyOn(stockCountService, 'saveMeasurements').mockRejectedValueOnce(new Error('Network Error')).mockResolvedValueOnce(answer(4))
    const { api, tracker } = setup()

    api.edit([row('7')])
    await vi.advanceTimersByTimeAsync(600)
    expect(api.state.value).toBe('error')
    expect(api.message.value).toBe('Não foi possível salvar esta medição. Verifique a conexão.')
    expect(api.rows.value).toEqual([row('7')])
    expect(tracker.indicator.value).toBe('error')

    await api.retry()
    expect(save.mock.calls[1]![2]).toEqual({ version: 3, measurements: [{ quantity: '7', unit: 'un' }] })
    expect(api.state.value).toBe('saved')
  })

  it('puts MEASUREMENT_INVALID on its row and does not try again alone', async () => {
    // Stock-Count 10 · case 12
    const save = vi
      .spyOn(stockCountService, 'saveMeasurements')
      .mockRejectedValue(new ApiError(422, 'MEASUREMENT_INVALID', 'Use até 3 casas decimais.', { 'measurements.1.quantity': 'Use até 3 casas decimais.' }))
    const { api } = setup()

    api.edit([{ quantity: '3', unit: null, packageId: BOX_12.id }, row('6.5')])
    await vi.advanceTimersByTimeAsync(5000)

    expect(save).toHaveBeenCalledTimes(1)
    expect(api.state.value).toBe('error')
    expect(api.rowErrors.value).toEqual({ 1: 'Use até 3 casas decimais.' })
  })

  it('asks the screen to read the execution again when it is no longer the responsible', async () => {
    vi.spyOn(stockCountService, 'saveMeasurements').mockRejectedValue(new ApiError(403, 'NOT_RESPONSIBLE', 'Só o responsável...'))
    const { api } = setup()

    api.edit([row('1')])
    await vi.advanceTimersByTimeAsync(600)

    expect(changed).toBe(1)
    expect(api.state.value).toBe('error')
  })

  it('asks the screen to read the execution again when the card is of another person (CARD_NOT_YOURS)', async () => {
    // Stock-Count 56 · case 31
    vi.spyOn(stockCountService, 'saveMeasurements').mockRejectedValue(new ApiError(403, 'CARD_NOT_YOURS', 'Este grupo é de Carla Lima.'))
    const { api } = setup()

    api.edit([row('1')])
    await vi.advanceTimersByTimeAsync(600)

    expect(changed).toBe(1)
    expect(api.state.value).toBe('error')
  })

  it('asks to measure again when the item moved while measuring; the next measurement goes with the restart', async () => {
    // Stock-Count 70 · case 04: the API refuses a restart with no part for an item that is not semi-prepared
    const save = vi
      .spyOn(stockCountService, 'saveMeasurements')
      .mockRejectedValueOnce(new ApiError(409, 'ITEM_MOVED_WHILE_MEASURING', 'x'))
      .mockResolvedValueOnce(answer(4))
      .mockResolvedValueOnce(answer(5))
    const { api } = setup()

    api.edit([row('40')])
    await vi.advanceTimersByTimeAsync(600)
    expect(api.moved.value).toBe(true)
    expect(api.state.value).toBe('idle')

    await api.restart()
    expect(save).toHaveBeenCalledTimes(1)
    expect(api.moved.value).toBe(false)
    expect(api.restarting.value).toBe(true)
    expect(api.rows.value).toEqual([{ quantity: null, unit: 'un', packageId: null }])

    api.edit([row('38')])
    await vi.advanceTimersByTimeAsync(600)
    expect(save).toHaveBeenLastCalledWith(EXECUTION_ID, executionItem().id, { version: 3, measurements: [{ quantity: '38', unit: 'un' }], restart: true })
    expect(api.restarting.value).toBe(false)

    api.edit([row('39')])
    await vi.advanceTimersByTimeAsync(600)
    expect(save).toHaveBeenLastCalledWith(EXECUTION_ID, executionItem().id, { version: 4, measurements: [{ quantity: '39', unit: 'un' }] })
  })

  it('restarts a semi-prepared item at once, with no part', async () => {
    // Stock-Count 19 · case 10
    const save = vi
      .spyOn(stockCountService, 'saveMeasurements')
      .mockRejectedValueOnce(new ApiError(409, 'ITEM_MOVED_WHILE_MEASURING', 'x'))
      .mockResolvedValueOnce({ ...SEMI_ITEM, version: 3, labels_read: 0 })
    const { api } = setup(SEMI_ITEM)

    api.edit([{ quantity: '1', unit: 'kg', packageId: null }])
    await vi.advanceTimersByTimeAsync(600)
    await api.restart()
    expect(save).toHaveBeenLastCalledWith(EXECUTION_ID, SEMI_ITEM.id, { version: 2, measurements: [], restart: true })
    expect(api.moved.value).toBe(false)
    expect(saved.at(-1)!.version).toBe(3)
  })

  it('goes back to the saved value when a restart is given up', async () => {
    // Stock-Count 70 · case 04
    vi.spyOn(stockCountService, 'saveMeasurements').mockRejectedValueOnce(new ApiError(409, 'ITEM_MOVED_WHILE_MEASURING', 'x'))
    const { api, tracker } = setup()
    const before = api.rows.value
    api.edit([row('40')])
    await vi.advanceTimersByTimeAsync(600)
    await api.restart()
    expect(tracker.pending.value).toBe(true)

    api.acknowledge()
    expect(api.rows.value).toEqual(before)
    expect(api.restarting.value).toBe(false)
    expect(tracker.pending.value).toBe(false)
  })

  it('"Não há etiquetas" saves no part for a semi-prepared item', async () => {
    // Stock-Count 19 · case 10
    const semi = executionItem({ status: 'pending', measurements: [], total: null, version: 1 })
    const save = vi.spyOn(stockCountService, 'saveMeasurements').mockResolvedValue(answer(2, { status: 'counted', measurements: [], total: null }))
    const { api } = setup(semi)

    await api.noLabels()
    expect(save).toHaveBeenCalledWith(EXECUTION_ID, semi.id, { version: 1, measurements: [] })
    expect(api.state.value).toBe('saved')
  })
})
