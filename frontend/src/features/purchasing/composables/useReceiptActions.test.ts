import { QueryClient, VueQueryPlugin } from '@tanstack/vue-query'
import { mount } from '@vue/test-utils'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { defineComponent, ref } from 'vue'

import { ApiError } from '@/shared/api/errors'

import { purchasingKeys, RECEIPT_CANCELLED_NOTICE, RECEIPT_CORRECTED_NOTICE } from '../constants'
import { placedPurchase } from '../purchase.fixtures'
import { purchaseService } from '../service'
import { useReceiptActions } from './useReceiptActions'

const announce = vi.fn()

afterEach(() => {
  announce.mockReset()
  vi.restoreAllMocks()
})

function setup() {
  const purchase = placedPurchase()
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } })
  let api!: ReturnType<typeof useReceiptActions>
  mount(
    defineComponent({
      setup() {
        api = useReceiptActions(ref(purchase.id), announce)
        return () => null
      },
    }),
    { global: { plugins: [[VueQueryPlugin, { queryClient: client }]] } },
  )
  return { purchase, client, api, item: purchase.items[0]! }
}

const error = (code: string, message = 'Falhou', fields: Record<string, string> = {}, status = 409) => new ApiError(status, code, message, fields)
const form = { quantity: '7', totalValue: '280.00', withoutSupplier: false, reason: 'Valor digitado errado', password: 'segredo' }

describe('useReceiptActions (Purchasing 09 §8.5)', () => {
  it('cancels a receipt: cache updated and the notice announced', async () => {
    // case 14
    const { purchase, client, api, item } = setup()
    const saved = placedPurchase({ updated_at: '2026-12-19T12:00:00.000Z' })
    vi.spyOn(purchaseService, 'cancelReceipt').mockResolvedValue(saved)

    const result = await api.cancelReceipt(item, { reason: 'Entrega recusada', password: 'x' })

    expect(result).toBe('ok')
    expect(client.getQueryData(purchasingKeys.purchase(purchase.id))).toEqual(saved)
    expect(announce).toHaveBeenCalledWith(RECEIPT_CANCELLED_NOTICE)
  })

  it('puts a wrong password on the password field', async () => {
    // case 15
    const { api, item } = setup()
    vi.spyOn(purchaseService, 'cancelReceipt').mockRejectedValue(error('INVALID_PASSWORD', 'Senha incorreta.', { password: 'Senha incorreta.' }, 422))

    expect(await api.cancelReceipt(item, { reason: 'Entrega recusada', password: 'x' })).toBe('error')

    expect(api.feedback.value?.fields.password).toBe('Senha incorreta.')
  })

  it('shows INSUFFICIENT_STOCK as an alert with the message of the API', async () => {
    // case 16
    const { api, item } = setup()
    vi.spyOn(purchaseService, 'cancelReceipt').mockRejectedValue(error('INSUFFICIENT_STOCK', 'O saldo não cobre o estorno.'))

    await api.cancelReceipt(item, { reason: 'Entrega recusada', password: 'x' })

    expect(api.feedback.value?.alert).toBe('O saldo não cobre o estorno.')
  })

  it('closes, reads again and warns when somebody already changed the line', async () => {
    // case 17
    const { purchase, client, api, item } = setup()
    const invalidate = vi.spyOn(client, 'invalidateQueries')
    vi.spyOn(purchaseService, 'cancelReceipt').mockRejectedValue(error('ITEM_NOT_RECEIVED', 'Este insumo não está mais recebido.'))

    expect(await api.cancelReceipt(item, { reason: 'Entrega recusada', password: 'x' })).toBe('gone')

    expect(announce).toHaveBeenCalledWith('Este insumo não está mais recebido.', 'danger')
    expect(invalidate).toHaveBeenCalledWith({ queryKey: purchasingKeys.purchase(purchase.id) })
  })

  it('corrects a receipt and announces it', async () => {
    // case 18
    const { api, item } = setup()
    const send = vi.spyOn(purchaseService, 'correctReceipt').mockResolvedValue(placedPurchase())

    expect(await api.correctReceipt(item, form)).toBe('ok')

    expect(announce).toHaveBeenCalledWith(RECEIPT_CORRECTED_NOTICE)
    expect(send.mock.calls[0]![2]).toMatchObject({ quantity: '7', unit: 'kg', total_value: '280.00', without_supplier: false, password: 'segredo' })
  })

  it('flags the supplier problem and resends with without_supplier when the box is marked', async () => {
    // case 19
    const { api, item } = setup()
    const send = vi.spyOn(purchaseService, 'correctReceipt').mockRejectedValueOnce(error('SUPPLIER_NOT_LINKED', 'Sem vínculo.', {}, 422))
    send.mockResolvedValue(placedPurchase())

    await api.correctReceipt(item, form)
    expect(api.supplierProblem.value).toBe(true)
    expect(api.feedback.value?.alert).toBe('Sem vínculo.')

    await api.correctReceipt(item, { ...form, withoutSupplier: true })
    expect(send.mock.calls[1]![2]).toMatchObject({ without_supplier: true })
    expect(api.supplierProblem.value).toBe(false)
  })

  it('corrects without supplier at once when the active receipt came without one on a line that has a supplier', async () => {
    // case 20
    const { api, item } = setup()
    const send = vi.spyOn(purchaseService, 'correctReceipt').mockResolvedValue(placedPurchase())
    const noSupplierReceipt = { ...item, receipt: { ...item.receipt!, supplier: null } }

    await api.correctReceipt(noSupplierReceipt, form)

    expect(send.mock.calls[0]![2]).toMatchObject({ without_supplier: true })
  })
})
