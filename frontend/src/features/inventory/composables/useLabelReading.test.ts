import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { mount } from '@vue/test-utils'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { defineComponent } from 'vue'

import { ApiError } from '@/shared/api/errors'

import { inventoryKeys } from '../constants'
import { LOT_ID, ORDER_ID, WHOLE_LOT_ID, labelInfo, labelUse, lotByCode, wholeInfo } from '../label-reading.fixtures'
import { inventoryService } from '../service'
import { useLabelReading } from './useLabelReading'

function setup() {
  const queryClient = new QueryClient({ defaultOptions: { queries: { retry: false } } })
  const invalidate = vi.spyOn(queryClient, 'invalidateQueries')
  let api!: ReturnType<typeof useLabelReading>
  mount(
    defineComponent({
      setup() {
        api = useLabelReading()
        return () => null
      },
    }),
    { global: { plugins: [[VueQueryPlugin, { queryClient }]] } },
  )
  return { api, invalidate }
}

afterEach(() => vi.restoreAllMocks())

describe('useLabelReading (Inventory 32 §10.3 · cases 16 to 25)', () => {
  it('reads a stored portion: one GET and one POST, into the list', async () => {
    // Case 16
    const use = labelUse()
    const get = vi.spyOn(inventoryService, 'getLabel').mockResolvedValue(labelInfo())
    const post = vi.spyOn(inventoryService, 'useLabel').mockResolvedValue(use)
    const { api, invalidate } = setup()

    await api.read(LOT_ID, 4)

    expect(get).toHaveBeenCalledWith(LOT_ID, 4)
    expect(post).toHaveBeenCalledWith({ lot_id: LOT_ID, portion_number: 4 })
    expect(api.entries.value.map((entry) => entry.use.id)).toEqual([use.id])
    expect(api.feedback.value).toMatchObject({
      tone: 'success',
      title: 'Saiu do estoque: Porção 4 de 10',
      text: 'Molho de Tomate Rústico · 0,5 kg · lote OP-2026-084',
    })
    // Case 25
    expect(invalidate).toHaveBeenCalledWith({ queryKey: inventoryKeys.all })
    expect(api.changed.value).toBe(true)
  })

  it('does not read the same portion twice in a session', async () => {
    // Case 17
    vi.spyOn(inventoryService, 'getLabel').mockResolvedValue(labelInfo())
    vi.spyOn(inventoryService, 'useLabel').mockResolvedValue(labelUse())
    const { api } = setup()
    await api.read(LOT_ID, 4)
    vi.mocked(inventoryService.getLabel).mockClear()

    await api.read(LOT_ID, 4)

    expect(inventoryService.getLabel).not.toHaveBeenCalled()
    expect(api.feedback.value).toMatchObject({ tone: 'warning', title: 'Já lida agora', text: 'Porção 4 de 10 de Molho de Tomate Rústico. Nada mudou.' })
    expect(api.feedback.value?.action?.kind).toBe('undo')
  })

  it('opens the whole lot panel and takes a quantity', async () => {
    // Case 18
    vi.spyOn(inventoryService, 'getLabel').mockResolvedValue(wholeInfo())
    const post = vi.spyOn(inventoryService, 'useLabel').mockResolvedValue(labelUse({ quantity: '1.200', portion_label: 'Lote inteiro' }))
    const { api } = setup()

    await api.read(WHOLE_LOT_ID, 1)
    expect(api.panel.value).toMatchObject({ kind: 'whole', tab: 'take' })
    await api.take(null)
    expect(api.fieldError.value).toBe('Informe uma quantidade maior que zero.')
    await api.take('1.200')

    expect(post).toHaveBeenCalledWith({ lot_id: WHOLE_LOT_ID, portion_number: 1, quantity: '1.200' })
    expect(api.entries.value[0]?.whole).toBe(true)
    expect(api.feedback.value?.title).toBe('Saiu do estoque: 1,2 kg')
    expect(api.panel.value.kind).toBe('scan')
  })

  it('offers to give back a used label, with no quantity on a portion', async () => {
    // Case 19
    const earlier = labelUse({ actor_name: 'Ana' })
    vi.spyOn(inventoryService, 'getLabel').mockResolvedValue(
      labelInfo({ can_use: false, use_refusal: 'LABEL_ALREADY_USED', status: 'used', uses: [earlier] }),
    )
    const back = vi.spyOn(inventoryService, 'returnLabel').mockResolvedValue({ use: earlier, corrected_lot: null })
    const { api } = setup()

    await api.read(LOT_ID, 4)
    expect(api.panel.value).toMatchObject({ kind: 'return', use: { id: earlier.id } })
    await api.giveBack(earlier)

    expect(back).toHaveBeenCalledWith(earlier.id, {})
    expect(api.feedback.value?.title).toBe('Voltou ao estoque: Porção 4 de 10')
  })

  it('reads again when someone else read the label between the GET and the POST', async () => {
    const earlier = labelUse({ actor_name: 'Bruno' })
    const get = vi
      .spyOn(inventoryService, 'getLabel')
      .mockResolvedValueOnce(labelInfo())
      .mockResolvedValueOnce(labelInfo({ can_use: false, use_refusal: 'LABEL_ALREADY_USED', uses: [earlier] }))
    vi.spyOn(inventoryService, 'useLabel').mockRejectedValue(new ApiError(409, 'LABEL_ALREADY_USED', 'Já usada.'))
    const { api } = setup()

    await api.read(LOT_ID, 4)

    expect(get).toHaveBeenCalledTimes(2)
    expect(api.panel.value).toMatchObject({ kind: 'return', use: { id: earlier.id } })
  })

  it('links the next reading to a completed order after a correction', async () => {
    // Case 20
    const earlier = labelUse({ reference: { id: ORDER_ID, code: 'OP-2026-091' } })
    vi.spyOn(inventoryService, 'getLabel').mockResolvedValue(labelInfo())
    vi.spyOn(inventoryService, 'returnLabel').mockResolvedValue({
      use: earlier,
      corrected_lot: { id: WHOLE_LOT_ID, code: 'OP-2026-091', item_name: 'Lasanha Bolonhesa', expires_at: '2026-12-08T10:00:00Z' },
    })
    const post = vi.spyOn(inventoryService, 'useLabel').mockResolvedValue(labelUse())
    const { api } = setup()

    await api.giveBack(earlier)
    expect(api.panel.value.kind).toBe('returned')
    api.startCorrection()
    expect(api.correction.value).toEqual({ useId: earlier.id, orderCode: 'OP-2026-091' })
    await api.read(LOT_ID, 4)
    await api.read(LOT_ID, 5)

    expect(post.mock.calls[0]?.[0]).toEqual({ lot_id: LOT_ID, portion_number: 4, corrects_use_id: earlier.id })
    expect(post.mock.calls[1]?.[0]).toEqual({ lot_id: LOT_ID, portion_number: 4 })
  })

  it('undoes a portion and a whole lot reading', async () => {
    // Case 21
    vi.spyOn(inventoryService, 'getLabel').mockResolvedValueOnce(labelInfo()).mockResolvedValueOnce(wholeInfo())
    const portion = labelUse()
    const pot = labelUse({ quantity: '2.000', remaining_quantity: '1.500', portion_label: 'Lote inteiro' })
    vi.spyOn(inventoryService, 'useLabel').mockResolvedValueOnce(portion).mockResolvedValueOnce(pot)
    const back = vi.spyOn(inventoryService, 'returnLabel').mockResolvedValue({ use: portion, corrected_lot: null })
    const { api } = setup()
    await api.read(LOT_ID, 4)
    await api.read(WHOLE_LOT_ID, 1)
    await api.take('2.000')

    await api.undo(api.entries.value[1]!)
    await api.undo(api.entries.value[0]!)

    expect(back).toHaveBeenNthCalledWith(1, portion.id, {})
    expect(back).toHaveBeenNthCalledWith(2, pot.id, { quantity: '1.500' })
    expect(api.entries.value).toEqual([])
    expect(api.feedback.value?.title).toBe('Leitura desfeita: Lote inteiro voltou ao estoque.')
  })

  it('labels a leftover smaller than the label', async () => {
    // Case 22
    const use = labelUse()
    vi.spyOn(inventoryService, 'getLabel').mockResolvedValue(labelInfo())
    vi.spyOn(inventoryService, 'useLabel').mockResolvedValue(use)
    const post = vi.spyOn(inventoryService, 'labelLeftover').mockResolvedValue({
      use: { ...use, can_label_leftover: false, can_return: false },
      portion: { id: LOT_ID, number: 11, label: 'Sobra da Porção 4' },
    })
    const { api } = setup()
    await api.read(LOT_ID, 4)
    const entry = api.entries.value[0]!
    api.openLeftover(entry)

    await api.leftover(entry, '0.500')
    expect(api.fieldError.value).toBe('A sobra tem que ser menor que a etiqueta (0,5 kg).')
    expect(post).not.toHaveBeenCalled()
    await api.leftover(entry, '0.200')

    expect(post).toHaveBeenCalledWith(use.id, { quantity: '0.200' })
    expect(api.entries.value[0]).toMatchObject({ leftover: '0.200', use: { can_label_leftover: false, can_return: false } })
    expect(api.feedback.value).toMatchObject({ title: 'Sobra etiquetada: 0,2 kg', action: { kind: 'lot', lotId: LOT_ID } })
  })

  it('offers the discard of an expired lot', async () => {
    // Case 23
    vi.spyOn(inventoryService, 'getLabel').mockResolvedValue(labelInfo({ can_use: false, use_refusal: 'LABEL_LOT_EXPIRED', lot_status: 'expired' }))
    const discard = vi.spyOn(inventoryService, 'discardLot').mockResolvedValue({} as never)
    const { api } = setup()

    await api.read(LOT_ID, 4)
    expect(api.feedback.value).toMatchObject({ title: 'Lote vencido. Não pode ser usado.', action: { kind: 'discard' } })
    const action = api.feedback.value!.action!
    if (action.kind === 'discard') api.openDiscard(action.info)
    await api.discard()

    expect(discard).toHaveBeenCalledWith(LOT_ID)
    expect(api.feedback.value?.title).toBe('Lote OP-2026-084 descartado. A perda foi lançada com o motivo "Validade vencida".')
  })

  it('marks nothing changed when the discard is refused', async () => {
    vi.spyOn(inventoryService, 'getLabel').mockResolvedValue(labelInfo({ can_use: false, use_refusal: 'LABEL_LOT_EXPIRED', lot_status: 'expired' }))
    vi.spyOn(inventoryService, 'discardLot').mockRejectedValue(new ApiError(409, 'LOT_DEPLETED', 'Este lote não tem saldo.'))
    const { api } = setup()
    await api.read(LOT_ID, 4)
    api.openDiscard(labelInfo({ lot_status: 'expired' }))

    await api.discard()

    expect(api.feedback.value).toMatchObject({ tone: 'danger', title: 'Este lote não tem saldo.' })
    expect(api.changed.value).toBe(false)
  })

  it('puts a quantity refusal under the field, with the text for every role', async () => {
    // Case 24
    vi.spyOn(inventoryService, 'getLabel').mockResolvedValue(wholeInfo())
    vi.spyOn(inventoryService, 'useLabel').mockRejectedValue(
      new ApiError(422, 'LABEL_QUANTITY_EXCEEDS_LOT', 'Maior que o saldo do lote.', { quantity: 'Maior que o saldo do lote.' }),
    )
    const { api } = setup()
    await api.read(WHOLE_LOT_ID, 1)

    await api.take('9.000')

    expect(api.fieldError.value).toBe('A quantidade é maior do que há no lote. Confira e digite de novo.')
    expect(api.panel.value.kind).toBe('whole')
  })

  it('refreshes the portions of the typed lot after a reading, and never a whole lot (Production 21 Revisão 5)', async () => {
    const used = lotByCode({
      portions: lotByCode().portions.map((portion) => (portion.number === 2 ? { ...portion, status: 'used' as const } : portion)),
    })
    const byCode = vi.spyOn(inventoryService, 'getLotByCode').mockResolvedValueOnce(lotByCode()).mockResolvedValueOnce(used)
    vi.spyOn(inventoryService, 'getLabel').mockResolvedValue(labelInfo({ portion_number: 2 }))
    vi.spyOn(inventoryService, 'useLabel').mockResolvedValue(labelUse())
    const { api } = setup()

    await api.findLot('OP-2026-084')
    await api.read(LOT_ID, 2)
    await vi.waitFor(() => expect(api.lookup.value.lot).toStrictEqual(used))
    expect(byCode).toHaveBeenLastCalledWith('OP-2026-084')

    byCode.mockClear()
    byCode.mockResolvedValueOnce(lotByCode({ id: WHOLE_LOT_ID, portioning: 'whole' }))
    vi.mocked(inventoryService.getLabel).mockResolvedValue(labelInfo({ portion_number: 3 }))
    await api.findLot('OP-2026-090')
    await api.read(LOT_ID, 3)
    expect(byCode).toHaveBeenCalledTimes(1)
  })

  it('reads into an order and finds a portion by its label', async () => {
    vi.spyOn(inventoryService, 'getLotByCode').mockResolvedValue(lotByCode())
    vi.spyOn(inventoryService, 'getLabel').mockResolvedValue(labelInfo({ portion_number: 2 }))
    const inOrder = vi.spyOn(inventoryService, 'useLabelInOrder').mockResolvedValue(labelUse())
    const { api } = setup()
    api.reset({ order: { id: ORDER_ID, code: 'OP-2026-095' } })

    await api.readByLabel('OP-2026-084', 'Porção 2 de 4')
    await api.readByLabel('OP-2026-084', 'Porção 9 de 4')

    expect(inOrder).toHaveBeenCalledWith(ORDER_ID, { lot_id: LOT_ID, portion_number: 2 })
    expect(api.feedback.value?.title).toBe('Lote não encontrado.')
  })
})
