import { afterEach, describe, expect, it, vi } from 'vitest'

import { ApiError } from '@/shared/api/errors'

import { COUNT_LABEL_READ, countLabel, POT_LABEL, SEMI_ITEM } from '../fixtures'
import { stockCountService } from '../service'
import { useCountLabelReading } from './useCountLabelReading'

const ID = 'b5c6d7e8-f9a0-4b1c-8d2e-3f4a5b6c7d8e'
const USED = { label: countLabel({ portion_id: 'c2d3e4f5-a6b7-4c8d-9e9f-0a1b2c3d4e5f', label: 'Porção 3', already_used: true }), item: COUNT_LABEL_READ.item }

afterEach(() => vi.restoreAllMocks())

describe('useCountLabelReading', () => {
  it('lists ok, used and refused readings, the newest first, and a repeated one only once', async () => {
    // Stock-Count 19 · case 05
    const read = vi
      .spyOn(stockCountService, 'readCountLabel')
      .mockResolvedValueOnce(COUNT_LABEL_READ)
      .mockResolvedValueOnce(USED)
      .mockRejectedValueOnce(new ApiError(422, 'LABEL_ITEM_NOT_IN_COUNT', 'Esta etiqueta é de Fundo de Peixe, que não está nesta contagem.'))
      .mockResolvedValueOnce(COUNT_LABEL_READ)
    const changed = vi.fn()
    const reading = useCountLabelReading(ID, { onChanged: changed })

    await reading.read({ lot_id: COUNT_LABEL_READ.label.lot_id, portion_number: 1 })
    await reading.read({ code: 'L-0231-3' })
    await reading.read({ code: 'OP-2026-077-1' })
    await reading.read({ lot_id: COUNT_LABEL_READ.label.lot_id, portion_number: 1 })

    expect(read).toHaveBeenCalledTimes(4)
    expect(reading.rows.value.map((row) => row.status)).toEqual(['refused', 'used', 'ok'])
    expect(reading.rows.value[0]).toMatchObject({ title: 'OP-2026-077-1', message: 'Esta etiqueta é de Fundo de Peixe, que não está nesta contagem.' })
    expect(reading.notice.value).toEqual({ tone: 'neutral', title: 'Etiqueta já lida nesta contagem.' })
    expect(reading.readCount.value).toBe(2)
    expect(reading.itemCount.value).toBe(1)
    expect(reading.labelsOf(SEMI_ITEM.id)).toBe(2)
    expect(changed).toHaveBeenCalledTimes(3)
  })

  it.each([
    ['PORTION_REPLACED', 'Etiqueta trocada.', 'Leia a etiqueta nova, colada por cima desta.'],
    ['LABEL_WEIGHT_NOT_ALLOWED', 'Esta etiqueta não é pesada.', undefined],
    ['PORTION_NOT_FOUND', 'Etiqueta não encontrada.', undefined],
    ['NOT_RESPONSIBLE', 'Só o responsável pode medir.', undefined],
  ])('shows a refused reading as a notice (%s)', async (code, title, text) => {
    vi.spyOn(stockCountService, 'readCountLabel').mockRejectedValue(new ApiError(409, code, 'Só o responsável pode medir.'))
    const reading = useCountLabelReading(ID)
    await reading.read({ code: 'L-0231-1' })
    expect(reading.notice.value).toEqual({ tone: 'danger', title, text })
    expect(reading.rows.value).toEqual([])
  })

  it('asks the weight of a pot and reads it again with the weight; "Não ler" drops it', async () => {
    // Stock-Count 19 · case 06
    const read = vi
      .spyOn(stockCountService, 'readCountLabel')
      .mockRejectedValueOnce(new ApiError(422, 'LABEL_WEIGHT_REQUIRED', 'Pese o pote e informe o peso.'))
      .mockResolvedValueOnce({ label: POT_LABEL, item: COUNT_LABEL_READ.item })
      .mockRejectedValueOnce(new ApiError(422, 'LABEL_WEIGHT_REQUIRED', 'Pese o pote e informe o peso.'))
    const reading = useCountLabelReading(ID)

    await reading.read({ code: 'L-0240' })
    expect(reading.weightRequest.value).toEqual({ body: { code: 'L-0240' }, title: 'L-0240' })
    await reading.saveWeight('1.25', 'kg')
    expect(read).toHaveBeenLastCalledWith(ID, { code: 'L-0240', weight: '1.25', weight_unit: 'kg' })
    expect(reading.weightRequest.value).toBeNull()
    expect(reading.rows.value[0]).toMatchObject({ status: 'ok', label: POT_LABEL })

    await reading.read({ code: 'L-0241' })
    reading.skipWeight()
    expect(reading.weightRequest.value).toBeNull()
    expect(reading.rows.value).toHaveLength(1)
  })

  it('removes a reading with the DELETE of its item', async () => {
    // Stock-Count 19 · case 07
    vi.spyOn(stockCountService, 'readCountLabel').mockResolvedValue(COUNT_LABEL_READ)
    const remove = vi.spyOn(stockCountService, 'removeItemLabel').mockResolvedValue()
    const reading = useCountLabelReading(ID)
    await reading.read({ code: 'L-0231-1' })

    await reading.remove(reading.rows.value[0]!)
    expect(remove).toHaveBeenCalledWith(ID, SEMI_ITEM.id, COUNT_LABEL_READ.label.portion_id)
    expect(reading.rows.value).toEqual([])

    await reading.read({ code: 'L-0231-1' })
    remove.mockRejectedValueOnce(new ApiError(404, 'LABEL_NOT_READ', 'x'))
    await reading.remove(reading.rows.value[0]!)
    expect(reading.notice.value).toEqual({ tone: 'danger', title: 'Esta etiqueta não foi lida nesta contagem.' })
    expect(reading.rows.value).toEqual([])
  })
})
