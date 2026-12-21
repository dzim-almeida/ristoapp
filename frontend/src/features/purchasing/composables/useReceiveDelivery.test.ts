import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { flushPromises, mount } from '@vue/test-utils'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { defineComponent, ref } from 'vue'

import { ApiError } from '@/shared/api/errors'

import { DELIVERY_SAVED_NOTICE, PURCHASE_COMPLETED_NOTICE, PURCHASE_NOT_PLACED_NOTICE, purchasingKeys } from '../constants'
import { placedPurchase } from '../purchase.fixtures'
import { purchaseService } from '../service'
import type { DeliveryLineValues } from '../types'
import { orderLines } from '../utils'
import { useReceiveDelivery, type SubmitDelivery } from './useReceiveDelivery'

const announce = vi.fn()

afterEach(() => {
  announce.mockReset()
  vi.restoreAllMocks()
})

function setup() {
  const purchase = placedPurchase()
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } })
  let api!: ReturnType<typeof useReceiveDelivery>
  const Host = defineComponent({
    setup() {
      api = useReceiveDelivery(ref(purchase.id), announce)
      return () => null
    },
  })
  mount(Host, { global: { plugins: [[VueQueryPlugin, { queryClient: client }]] } })
  const order = purchase.orders[3]!
  const items = orderLines(purchase, order).pending
  const lines: DeliveryLineValues[] = items.map((each) => ({ purchaseItemId: each.id, missed: false, quantity: '24', totalValue: '84.00' }))
  const input: SubmitDelivery = { order, items, lines, when: { date: '18/12/2026', time: '14:40' }, withoutSupplier: false }
  return { purchase, client, api, input }
}

const apiError = (code: string, message = 'Falhou', fields: Record<string, string> = {}, status = 409) => new ApiError(status, code, message, fields)

describe('useReceiveDelivery (Purchasing 08 §8.5)', () => {
  it('saves: the answer goes to the cache and the notice says the stock was fed', async () => {
    // case 18
    const { purchase, client, api, input } = setup()
    const saved = placedPurchase({ updated_at: '2026-12-18T20:00:00.000Z' })
    vi.spyOn(purchaseService, 'receiveDelivery').mockResolvedValue(saved)

    const ok = await api.submit(input)

    expect(ok).toBe(true)
    expect(client.getQueryData(purchasingKeys.purchase(purchase.id))).toEqual(saved)
    expect(announce).toHaveBeenCalledWith(DELIVERY_SAVED_NOTICE)
    expect(api.feedback.value).toBeNull()
  })

  it('says the purchase was completed when the answer comes completed', async () => {
    // case 19
    const { api, input } = setup()
    vi.spyOn(purchaseService, 'receiveDelivery').mockResolvedValue(placedPurchase({ status: 'completed' }))

    await api.submit(input)

    expect(announce).toHaveBeenCalledWith(PURCHASE_COMPLETED_NOTICE)
  })

  it('puts a mismatch on the card with "Recarregar compra" and closes the modal', async () => {
    // case 20
    const { api, input } = setup()
    vi.spyOn(purchaseService, 'receiveDelivery').mockRejectedValue(apiError('DELIVERY_ITEMS_MISMATCH', 'A compra mudou.'))

    expect(await api.submit(input)).toBe(false)

    expect(api.feedback.value).toMatchObject({ card: 'A compra mudou.', mismatch: true })
    expect(api.keepModalOpen.value).toBe(false)
  })

  it('marks the line and the supplier problem when the supplier is no longer linked', async () => {
    // case 21
    const { api, input } = setup()
    vi.spyOn(purchaseService, 'receiveDelivery').mockRejectedValue(
      apiError('SUPPLIER_NOT_LINKED', 'Sem vínculo', { 'received.0.purchase_item_id': 'Sem vínculo' }, 422),
    )

    await api.submit(input)

    expect(api.feedback.value?.supplierProblem).toBe('not_linked')
    expect(api.feedback.value?.lines[input.items[0]!.id]).toEqual({ item: 'Sem vínculo' })
    expect(api.feedback.value?.problemItemId).toBe(input.items[0]!.id)
    expect(api.keepModalOpen.value).toBe(false)
  })

  it('flags an inactive supplier', async () => {
    // case 22
    const { api, input } = setup()
    vi.spyOn(purchaseService, 'receiveDelivery').mockRejectedValue(apiError('SUPPLIER_INACTIVE', 'Inativo', { supplier_id: 'Inativo' }))

    await api.submit(input)

    expect(api.feedback.value?.supplierProblem).toBe('inactive')
  })

  it('keeps the modal open with the error on the date when the delivery is in the future', async () => {
    // case 23
    const { api, input } = setup()
    vi.spyOn(purchaseService, 'receiveDelivery').mockRejectedValue(apiError('RECEIVED_AT_IN_FUTURE', 'No futuro.', { received_at: 'No futuro.' }, 422))

    await api.submit(input)

    expect(api.feedback.value?.when).toBe('No futuro.')
    expect(api.keepModalOpen.value).toBe(true)
  })

  it('reads the purchase again and warns when it is no longer waiting for deliveries', async () => {
    // case 24
    const { purchase, client, api, input } = setup()
    const invalidate = vi.spyOn(client, 'invalidateQueries')
    vi.spyOn(purchaseService, 'receiveDelivery').mockRejectedValue(apiError('PURCHASE_NOT_PLACED', 'x'))

    await api.submit(input)

    expect(announce).toHaveBeenCalledWith(PURCHASE_NOT_PLACED_NOTICE, 'danger')
    expect(invalidate).toHaveBeenCalledWith({ queryKey: purchasingKeys.purchase(purchase.id) })
    expect(api.feedback.value?.notPlaced).toBe(true)
  })

  it('sends without_supplier again when the user chose "Receber sem fornecedor"', async () => {
    // case 25
    const { api, input } = setup()
    const send = vi.spyOn(purchaseService, 'receiveDelivery').mockResolvedValue(placedPurchase())

    await api.submit({ ...input, withoutSupplier: true })

    expect(send.mock.calls[0]![1]).toMatchObject({ without_supplier: true, supplier_id: input.order.supplier!.id })
    await flushPromises()
  })

  it('shows a network error in the modal and keeps it open', async () => {
    const { api, input } = setup()
    vi.spyOn(purchaseService, 'receiveDelivery').mockRejectedValue(new ApiError(0, 'NETWORK_ERROR', 'Sem conexão.'))

    await api.submit(input)

    expect(api.feedback.value?.modal).toBe('Sem conexão.')
    expect(api.keepModalOpen.value).toBe(true)
  })
})
