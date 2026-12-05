import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { mount } from '@vue/test-utils'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { defineComponent } from 'vue'

import { ApiError } from '@/shared/api/errors'

import { LOT_ID, ORDER_ID, WHOLE_LOT_ID, labelInfo, labelUse, wholeInfo } from '../label-reading.fixtures'
import type { LabelBatch } from '../types'
import { deviceInventoryService } from './service'
import { useDeviceLabelReading } from './useDeviceLabelReading'

const play = vi.fn()
vi.mock('@/shared/composables/useDeviceSound', () => ({ useDeviceSound: () => ({ play }) }))

const COOK = '0f9a6c1e-7b2d-4e8f-9a3c-5d6e7f8a9b0c'

function setup() {
  const queryClient = new QueryClient({ defaultOptions: { queries: { retry: false } } })
  const invalidate = vi.spyOn(queryClient, 'invalidateQueries')
  let api!: ReturnType<typeof useDeviceLabelReading>
  mount(
    defineComponent({
      setup() {
        api = useDeviceLabelReading()
        return () => null
      },
    }),
    { global: { plugins: [[VueQueryPlugin, { queryClient }]] } },
  )
  return { api, invalidate }
}

const refusedAt = (index: number, code = 'LABEL_ALREADY_USED', message = 'Esta etiqueta já saiu do estoque.') =>
  new ApiError(409, code, message, {}, [{ field: `operations.${index}`, message }])

const BATCH: LabelBatch = { results: [{ kind: 'use', use: labelUse(), corrected_lot: null, portion: null }] }

afterEach(() => {
  vi.restoreAllMocks()
  play.mockClear()
})

describe('useDeviceLabelReading (Operational 10 §12)', () => {
  it('puts a stored portion in the list without writing anything', async () => {
    // case 5
    vi.spyOn(deviceInventoryService, 'getLabel').mockResolvedValue(labelInfo())
    const batch = vi.spyOn(deviceInventoryService, 'labelBatch')
    const { api } = setup()

    await api.read(LOT_ID, 4)

    expect(api.entries.value).toMatchObject([{ kind: 'use', quantity: null, leftover: null }])
    expect(api.feedback.value).toMatchObject({ tone: 'success', title: 'Lida: Porção 4 de 10', text: 'Molho de Tomate Rústico · 0,5 kg · lote OP-2026-084' })
    expect(batch).not.toHaveBeenCalled()
    expect(play).toHaveBeenCalledWith('ok')
    expect(api.count.value).toBe(1)
  })

  it('puts a refused label in the list as "Recusada", with the refusal sound, out of the count', async () => {
    // case 6
    vi.spyOn(deviceInventoryService, 'getLabel').mockResolvedValue(labelInfo({ use_refusal: 'PORTION_REPLACED', can_use: false }))
    const { api } = setup()

    await api.read(LOT_ID, 4)

    expect(api.entries.value).toMatchObject([
      { kind: 'refused', title: 'Etiqueta trocada.', text: 'Leia a etiqueta nova, colada por cima desta.', label: 'Molho de Tomate Rústico · Porção 4 de 10' },
    ])
    expect(play).toHaveBeenCalledWith('refused')
    expect(api.count.value).toBe(0)
    expect(api.canContinue.value).toBe(false)
  })

  it('refuses a GET error as a line too', async () => {
    vi.spyOn(deviceInventoryService, 'getLabel').mockRejectedValue(new ApiError(404, 'LOT_NOT_FOUND', 'Lote não encontrado.'))
    const { api } = setup()
    await api.read(LOT_ID, 7)
    expect(api.entries.value).toMatchObject([{ kind: 'refused', text: 'Lote não encontrado.', label: 'Porção 7' }])
  })

  it('answers "Já lida agora" for the same portion, without a new line nor sound', async () => {
    // case 7
    const get = vi.spyOn(deviceInventoryService, 'getLabel').mockResolvedValue(labelInfo())
    const { api } = setup()
    await api.read(LOT_ID, 4)
    play.mockClear()

    await api.read(LOT_ID, 4)

    expect(get).toHaveBeenCalledTimes(1)
    expect(api.entries.value).toHaveLength(1)
    expect(api.feedback.value).toMatchObject({ tone: 'warning', title: 'Já lida agora', text: 'Porção 4 de 10 de Molho de Tomate Rústico. Nada mudou.' })
    expect(play).not.toHaveBeenCalled()

    api.remove(api.entries.value[0]!.key)
    expect(api.entries.value).toHaveLength(0)
  })

  it('turns a used label into a return with "Incluir a devolução"', async () => {
    // case 8
    const use = labelUse()
    vi.spyOn(deviceInventoryService, 'getLabel').mockResolvedValue(labelInfo({ use_refusal: 'LABEL_ALREADY_USED', status: 'used', uses: [use] }))
    const { api } = setup()

    await api.read(LOT_ID, 4)
    expect(api.panel.value).toMatchObject({ kind: 'return', use: { id: use.id } })

    api.giveBack(use)
    expect(api.entries.value).toMatchObject([{ kind: 'return', use: { id: use.id }, quantity: null }])
    expect(api.panel.value).toEqual({ kind: 'scan' })
  })

  it('turns a whole lot into a use with the quantity typed', async () => {
    // case 9
    vi.spyOn(deviceInventoryService, 'getLabel').mockResolvedValue(wholeInfo())
    const { api } = setup()
    await api.read(WHOLE_LOT_ID, 1)
    expect(api.panel.value).toMatchObject({ kind: 'whole', tab: 'take' })

    api.take(null)
    expect(api.fieldError.value).toBe('Informe uma quantidade maior que zero.')

    api.take('1.200')
    expect(api.entries.value).toMatchObject([{ kind: 'use', quantity: '1.200', info: { lot: { id: WHOLE_LOT_ID } } }])
    expect(api.feedback.value).toMatchObject({ title: 'Lida: Lote inteiro', text: 'Caldo de Legumes · 1,2 kg · lote OP-2026-085' })
  })

  it('writes the list in one batch with who confirmed, the PIN and the order', async () => {
    // case 10
    vi.spyOn(deviceInventoryService, 'getLabel').mockResolvedValue(labelInfo())
    const batch = vi.spyOn(deviceInventoryService, 'labelBatch').mockResolvedValue(BATCH)
    const { api, invalidate } = setup()
    api.reset({ order: { id: ORDER_ID, code: 'OP-2026-090' } })
    await api.read(LOT_ID, 4)
    api.toIdentify()
    expect(api.stage.value).toBe('identify')
    expect(api.summary.value).toBe('1 etiqueta sai do estoque.')

    await api.save({ operator_id: COOK, pin: '1234' })

    expect(batch).toHaveBeenCalledWith({
      operator_id: COOK,
      pin: '1234',
      order_id: ORDER_ID,
      operations: [{ kind: 'use', lot_id: LOT_ID, portion_number: 4 }],
    })
    expect(invalidate).toHaveBeenCalledWith({ queryKey: ['device'] })
    expect(api.changed.value).toBe(true)
    expect(api.stage.value).toBe('result')
    expect(api.outcome.value).toMatchObject({ operatorId: COOK, summary: '1 etiqueta saiu do estoque.' })
    expect(api.entries.value).toEqual([])
  })

  it('marks the refused line and goes back to step 1; the PIN is kept nowhere', async () => {
    // case 11
    vi.spyOn(deviceInventoryService, 'getLabel')
      .mockResolvedValueOnce(labelInfo())
      .mockResolvedValueOnce(labelInfo({ portion_number: 5, portion_label: 'Porção 5 de 10' }))
    vi.spyOn(deviceInventoryService, 'labelBatch').mockRejectedValue(refusedAt(1))
    const { api, invalidate } = setup()
    await api.read(LOT_ID, 4)
    await api.read(LOT_ID, 5)
    api.toIdentify()
    play.mockClear()

    await api.save({ operator_id: COOK, pin: '1234' })

    // The list is newest first: operation 1 is the first reading (Porção 4)
    expect(api.entries.value.map((entry) => entry.kind)).toEqual(['use', 'refused'])
    expect(api.entries.value[1]).toMatchObject({ text: 'Esta etiqueta já saiu do estoque.', label: 'Molho de Tomate Rústico · Porção 4 de 10' })
    expect(api.stage.value).toBe('reading')
    expect(api.feedback.value).toMatchObject({ tone: 'danger', title: 'Nada foi gravado.', text: 'Remova a etiqueta recusada e continue.' })
    expect(play).toHaveBeenCalledWith('refused')
    expect(api.changed.value).toBe(false)
    expect(invalidate).not.toHaveBeenCalled()
    const state = [api.entries, api.feedback, api.outcome, api.pinError, api.saveError, api.correction, api.lookup].map((ref) => ref.value)
    expect(JSON.stringify(state)).not.toContain('1234')
  })

  it('keeps a wrong PIN on step 2', async () => {
    vi.spyOn(deviceInventoryService, 'getLabel').mockResolvedValue(labelInfo())
    vi.spyOn(deviceInventoryService, 'labelBatch').mockRejectedValue(new ApiError(401, 'INVALID_PIN', 'PIN incorreto.', { remaining_attempts: '2' }))
    const { api } = setup()
    await api.read(LOT_ID, 4)
    api.toIdentify()
    await api.save({ operator_id: COOK, pin: '9999' })
    expect(api.stage.value).toBe('identify')
    expect(api.pinError.value?.code).toBe('INVALID_PIN')
  })

  it('says "Sem conexão." when the batch does not reach the server', async () => {
    vi.spyOn(deviceInventoryService, 'getLabel').mockResolvedValue(labelInfo())
    vi.spyOn(deviceInventoryService, 'labelBatch').mockRejectedValue(new ApiError(0, 'NETWORK_ERROR', 'Sem rede.'))
    const { api } = setup()
    await api.read(LOT_ID, 4)
    api.toIdentify()
    await api.save({ operator_id: COOK, pin: '1234' })
    expect(api.saveError.value).toEqual({ title: 'Sem conexão.', text: 'Nada foi gravado. Tente de novo.' })
  })

  it('sends the leftover of a reading of the list in the same batch; its refusal marks the reading', async () => {
    // case 12
    vi.spyOn(deviceInventoryService, 'getLabel').mockResolvedValue(labelInfo())
    const batch = vi.spyOn(deviceInventoryService, 'labelBatch').mockRejectedValue(refusedAt(1, 'LABEL_LEFTOVER_INVALID', 'Sobra inválida.'))
    const { api } = setup()
    await api.read(LOT_ID, 4)
    api.openLeftover(api.entries.value[0]!.key)
    api.leftover('0.500')
    expect(api.fieldError.value).toBe('A sobra tem que ser menor que a etiqueta (0,5 kg).')
    api.leftover('0.200')
    expect(api.entries.value[0]).toMatchObject({ kind: 'use', leftover: '0.200' })
    api.toIdentify()

    await api.save({ operator_id: COOK, pin: '1234' })

    expect(batch.mock.calls[0]![0].operations).toEqual([
      { kind: 'use', lot_id: LOT_ID, portion_number: 4 },
      { kind: 'leftover', use_index: 0, quantity: '0.200' },
    ])
    expect(api.entries.value).toMatchObject([{ kind: 'refused', label: 'Molho de Tomate Rústico · Porção 4 de 10' }])
    expect(api.changed.value).toBe(false)
  })

  it('takes the leftover of an older reading as a line of its own', async () => {
    const use = labelUse()
    vi.spyOn(deviceInventoryService, 'getLabel').mockResolvedValue(labelInfo({ use_refusal: 'LABEL_ALREADY_USED', status: 'used', uses: [use] }))
    const { api } = setup()
    await api.read(LOT_ID, 4)
    api.openOldLeftover(use)
    api.leftover('0.100')
    expect(api.entries.value).toMatchObject([{ kind: 'leftover', use: { id: use.id }, quantity: '0.100' }])
    expect(api.canContinue.value).toBe(true)
  })

  it('refuses a new QR once the list has 50 operations', async () => {
    // case 13
    const get = vi.spyOn(deviceInventoryService, 'getLabel')
    for (let number = 1; number <= 50; number += 1) {
      get.mockResolvedValueOnce(labelInfo({ portion_number: number, portion_label: `Porção ${number} de 60` }))
    }
    const { api } = setup()
    for (let number = 1; number <= 50; number += 1) await api.read(LOT_ID, number)
    expect(api.full.value).toBe(true)

    await api.read(LOT_ID, 51)

    expect(get).toHaveBeenCalledTimes(50)
    expect(api.feedback.value).toMatchObject({ tone: 'warning', title: 'Grave estas leituras antes de ler mais. Cabem 50 por vez.' })
  })

  it('discards an expired lot with its own PIN, out of the list', async () => {
    // case 18 (the state)
    const info = labelInfo({ use_refusal: 'LABEL_LOT_EXPIRED', lot_status: 'expired', can_use: false })
    vi.spyOn(deviceInventoryService, 'getLabel').mockResolvedValue(info)
    const discard = vi.spyOn(deviceInventoryService, 'discardLot').mockResolvedValue()
    const batch = vi.spyOn(deviceInventoryService, 'labelBatch')
    const { api } = setup()
    await api.read(LOT_ID, 4)
    expect(api.feedback.value?.action).toMatchObject({ kind: 'discard' })

    api.openDiscard(info)
    api.askDiscard()
    expect(api.stage.value).toBe('discard')
    await api.discard({ operator_id: COOK, pin: '1234' })

    expect(discard).toHaveBeenCalledWith(LOT_ID, { operator_id: COOK, pin: '1234' })
    expect(batch).not.toHaveBeenCalled()
    expect(api.stage.value).toBe('reading')
    expect(api.changed.value).toBe(true)
    expect(api.feedback.value?.title).toBe('Lote OP-2026-084 descartado. A perda foi lançada com o motivo "Validade vencida".')
  })

  it('reads the right label after a return of a completed order with corrects_use_id', async () => {
    // case 17 (the state)
    const returned = labelUse({ reference: { id: ORDER_ID, code: 'OP-2026-070' } })
    vi.spyOn(deviceInventoryService, 'getLabel').mockResolvedValue(labelInfo())
    const batch = vi.spyOn(deviceInventoryService, 'labelBatch').mockResolvedValue(BATCH)
    const { api } = setup()

    api.startCorrection({ kind: 'return', use: returned, corrected_lot: returned.lot, portion: null })
    expect(api.correction.value).toEqual({ useId: returned.id, orderCode: 'OP-2026-070' })
    await api.read(LOT_ID, 4)
    api.toIdentify()
    await api.save({ operator_id: COOK, pin: '1234' })

    expect(batch.mock.calls[0]![0].operations).toEqual([{ kind: 'use', lot_id: LOT_ID, portion_number: 4, corrects_use_id: returned.id }])
  })
})
