import { flushPromises } from '@vue/test-utils'
import { AxiosError, AxiosHeaders, type AxiosResponse } from 'axios'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { ApiError } from '@/shared/api/errors'

import { COUNT_LABEL_READ, countLabel, POT_LABEL, SEMI_ITEM } from '../test-support/fixtures'
import { stockCountService } from '../service'
import { useCountLabelReading } from './useCountLabelReading'

const ID = 'b5c6d7e8-f9a0-4b1c-8d2e-3f4a5b6c7d8e'
const USED = { label: countLabel({ portion_id: 'c2d3e4f5-a6b7-4c8d-9e9f-0a1b2c3d4e5f', label: 'Porção 3', already_used: true }), item: COUNT_LABEL_READ.item }

beforeEach(() => void vi.spyOn(stockCountService, 'getLabelOwner').mockResolvedValue({ itemName: 'Creme', lotCode: 'L-0240' }))
afterEach(() => vi.restoreAllMocks())

/** What the http client really throws: an AxiosError with the API envelope, not an ApiError. */
function httpError(status: number, code: string, message: string): AxiosError {
  const config = { headers: new AxiosHeaders() }
  const data = { success: false, error: { code, message, field: null, details: [] } }
  const response = { status, data, statusText: '', headers: {}, config } as AxiosResponse
  return new AxiosError('Request failed', 'ERR_BAD_REQUEST', config, {}, response)
}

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

  it('shows a label of an item of another card as a refused row (CARD_NOT_YOURS)', async () => {
    // Stock-Count 56 · case 32
    vi.spyOn(stockCountService, 'readCountLabel').mockRejectedValue(new ApiError(403, 'CARD_NOT_YOURS', 'x'))
    const reading = useCountLabelReading(ID)
    await reading.read({ code: 'L-0231-1' })
    expect(reading.rows.value).toHaveLength(1)
    expect(reading.rows.value[0]).toMatchObject({ status: 'refused', message: 'Este insumo é do grupo de outra pessoa. Só o responsável do grupo lê as etiquetas dele.' })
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
    expect(reading.weightRequest.value).toEqual({ body: { code: 'L-0240' }, itemName: 'Creme', code: 'L-0240' })
    await reading.saveWeight('1.25', 'kg')
    expect(read).toHaveBeenLastCalledWith(ID, { code: 'L-0240', weight: '1.25', weight_unit: 'kg' })
    expect(reading.weightRequest.value).toBeNull()
    expect(reading.rows.value[0]).toMatchObject({ status: 'ok', label: POT_LABEL, weight: '1,25 kg' })

    await reading.read({ code: 'L-0241' })
    reading.skipWeight()
    expect(reading.weightRequest.value).toBeNull()
    expect(reading.rows.value).toHaveLength(1)
  })

  it('names the item of the pot, never on another pot, and asks the weight without the name too', async () => {
    // Stock-Count 70, Revisão 4
    vi.spyOn(stockCountService, 'readCountLabel').mockRejectedValue(new ApiError(422, 'LABEL_WEIGHT_REQUIRED', 'Pese o pote e informe o peso.'))
    let late!: (owner: { itemName: string; lotCode: string }) => void
    vi.mocked(stockCountService.getLabelOwner)
      .mockReturnValueOnce(new Promise((resolve) => (late = resolve)))
      .mockResolvedValueOnce({ itemName: 'Creme', lotCode: 'L-0241' })
      .mockRejectedValueOnce(new AxiosError('Network Error', 'ERR_NETWORK'))
    const reading = useCountLabelReading(ID)
    const pot = (number: number) => ({ lot_id: POT_LABEL.lot_id, portion_number: number })

    await reading.read(pot(1))
    expect(reading.weightRequest.value).toMatchObject({ itemName: null, code: null })
    reading.skipWeight()
    await reading.read(pot(2))
    await flushPromises()
    late({ itemName: 'Molho', lotCode: 'L-0240' })
    await flushPromises()
    expect(reading.weightRequest.value).toMatchObject({ itemName: 'Creme', code: 'L-0241' })

    reading.skipWeight()
    await reading.read(pot(3))
    await flushPromises()
    expect(reading.weightRequest.value).toMatchObject({ body: pot(3), itemName: null })
    expect(reading.notice.value).toBeNull()
  })

  it('reads the code of the error the http client throws: the pot asks its weight, a refusal shows its message', async () => {
    // Verification 2026-12-04, F3: the service rethrows the raw AxiosError
    vi.spyOn(stockCountService, 'readCountLabel')
      .mockRejectedValueOnce(httpError(422, 'LABEL_WEIGHT_REQUIRED', 'Pese o pote e informe o peso.'))
      .mockRejectedValueOnce(httpError(422, 'LABEL_ITEM_NOT_IN_COUNT', 'Esta etiqueta é de Fundo de Peixe, que não está nesta contagem.'))
      .mockRejectedValueOnce(httpError(404, 'PORTION_NOT_FOUND', 'Porção não encontrada.'))
      .mockRejectedValueOnce(new AxiosError('Network Error', 'ERR_NETWORK'))
    const reading = useCountLabelReading(ID)

    await reading.read({ code: 'OP-2026-002' })
    expect(reading.weightRequest.value).toMatchObject({ body: { code: 'OP-2026-002' } })
    expect(reading.notice.value).toBeNull()

    reading.skipWeight()
    await reading.read({ code: 'OP-2026-077-1' })
    expect(reading.rows.value[0]).toMatchObject({ status: 'refused', message: 'Esta etiqueta é de Fundo de Peixe, que não está nesta contagem.' })

    await reading.read({ code: 'OP-2026-001-11' })
    expect(reading.notice.value).toEqual({ tone: 'danger', title: 'Etiqueta não encontrada.', text: undefined })

    await reading.read({ code: 'OP-2026-001-1' })
    expect(reading.notice.value).toEqual({ tone: 'danger', title: 'Não foi possível ler a etiqueta. Tente novamente.' })
  })

  it('drops a removed reading the API no longer has, from the error the http client throws', async () => {
    vi.spyOn(stockCountService, 'readCountLabel').mockResolvedValue(COUNT_LABEL_READ)
    vi.spyOn(stockCountService, 'removeItemLabel').mockRejectedValue(httpError(409, 'LABEL_NOT_READ', 'Etiqueta não lida.'))
    const reading = useCountLabelReading(ID)
    await reading.read({ code: 'L-0231-1' })

    await reading.remove(reading.rows.value[0]!)

    expect(reading.rows.value).toEqual([])
    expect(reading.notice.value).toEqual({ tone: 'danger', title: 'Esta etiqueta não foi lida nesta contagem.' })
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
