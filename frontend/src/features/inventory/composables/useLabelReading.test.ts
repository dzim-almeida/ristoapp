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

describe('useLabelReading (Inventory 41 §10.3 · total take)', () => {
  it('reads a stored portion: one GET and one POST with no quantity, into the list', async () => {
    // case 04: a reading is a total take (decision 151)
    const use = labelUse()
    const get = vi.spyOn(inventoryService, 'getLabel').mockResolvedValue(labelInfo())
    const post = vi.spyOn(inventoryService, 'useLabel').mockResolvedValue(use)
    const { api, invalidate } = setup()

    await api.read(LOT_ID, 4)

    expect(get).toHaveBeenCalledWith(LOT_ID, 4)
    expect(post).toHaveBeenCalledWith({ lot_id: LOT_ID, portion_number: 4 })
    expect(api.entries.value.map((entry) => entry.use.id)).toEqual([use.id])
    expect(api.feedback.value).toMatchObject({ tone: 'success', title: 'Porção baixada.' })
    expect(invalidate).toHaveBeenCalledWith({ queryKey: inventoryKeys.all })
    expect(api.changed.value).toBe(true)
  })

  it('takes a whole lot in one reading, with no quantity asked (decision 151)', async () => {
    // case 04, whole lot
    const post = vi.spyOn(inventoryService, 'useLabel').mockResolvedValue(labelUse({ portion_label: 'Lote inteiro' }))
    vi.spyOn(inventoryService, 'getLabel').mockResolvedValue(wholeInfo())
    const { api } = setup()

    await api.read(WHOLE_LOT_ID, 1)

    expect(post).toHaveBeenCalledWith({ lot_id: WHOLE_LOT_ID, portion_number: 1 })
    expect(api.panel.value).toEqual({ kind: 'scan' })
    expect(api.feedback.value).toMatchObject({ tone: 'success', title: 'Pote baixado: o lote acabou.' })
  })

  it('does not read the same portion twice in a session, and offers no undo', async () => {
    // case 17, changed by Inventory 41: the reading is not undone here
    vi.spyOn(inventoryService, 'getLabel').mockResolvedValue(labelInfo())
    vi.spyOn(inventoryService, 'useLabel').mockResolvedValue(labelUse())
    const { api } = setup()
    await api.read(LOT_ID, 4)
    vi.mocked(inventoryService.getLabel).mockClear()

    await api.read(LOT_ID, 4)

    expect(inventoryService.getLabel).not.toHaveBeenCalled()
    expect(api.feedback.value).toMatchObject({ tone: 'warning', title: 'Já lida agora', text: 'Porção 4 de 10 de Molho de Tomate Rústico. Nada mudou.' })
    expect(api.feedback.value?.action).toBeUndefined()
  })

  it('refuses a label already used with no return offered: the panel stays on the scan', async () => {
    // case 05 (Inventory 41 §16): "já usada" is a refusal, never "Devolver"
    vi.spyOn(inventoryService, 'getLabel').mockResolvedValue(labelInfo({ can_use: false, use_refusal: 'LABEL_ALREADY_USED', uses: [labelUse()] }))
    const post = vi.spyOn(inventoryService, 'useLabel')
    const { api } = setup()

    await api.read(LOT_ID, 4)

    expect(post).not.toHaveBeenCalled()
    expect(api.panel.value).toEqual({ kind: 'scan' })
    expect(api.feedback.value?.tone).toBe('danger')
    expect(api.feedback.value?.action).toBeUndefined()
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
    expect(api.panel.value).toEqual({ kind: 'scan' })
    expect(api.feedback.value?.tone).toBe('danger')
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

  it('offers the discard of an expired lot, and sends it with the justification (decision 163)', async () => {
    // case 06
    vi.spyOn(inventoryService, 'getLabel').mockResolvedValue(labelInfo({ lot_status: 'expired', use_refusal: 'LABEL_LOT_EXPIRED' }))
    const discard = vi.spyOn(inventoryService, 'discardExpiredLot').mockResolvedValue({} as never)
    const { api, invalidate } = setup()

    await api.read(LOT_ID, 4)
    expect(api.feedback.value?.action?.kind).toBe('discard')

    api.openDiscard(labelInfo({ lot_status: 'expired' }))
    await api.discard('  Venceu na câmara fria  ')

    expect(discard).toHaveBeenCalledWith(LOT_ID, 'Venceu na câmara fria')
    expect(api.panel.value).toEqual({ kind: 'scan' })
    expect(invalidate).toHaveBeenCalledWith({ queryKey: inventoryKeys.all })
  })

  it('does not discard with a justification under 10 characters', async () => {
    // case 06: the rule is checked here too, not only on the button
    const discard = vi.spyOn(inventoryService, 'discardExpiredLot')
    const { api } = setup()
    api.openDiscard(labelInfo({ lot_status: 'expired' }))

    await api.discard('curto')

    expect(discard).not.toHaveBeenCalled()
    expect(api.fieldError.value).toBe('Escreva ao menos 10 caracteres.')
  })

  it('puts the 422 of the justification under the field, and marks nothing changed', async () => {
    vi.spyOn(inventoryService, 'discardExpiredLot').mockRejectedValue(new ApiError(422, 'VALIDATION_ERROR', 'Justificativa curta.'))
    const { api } = setup()
    api.openDiscard(labelInfo({ lot_status: 'expired' }))

    await api.discard('justificativa longa o bastante')

    expect(api.fieldError.value).toBe('Escreva ao menos 10 caracteres.')
    expect(api.changed.value).toBe(false)
  })
})
