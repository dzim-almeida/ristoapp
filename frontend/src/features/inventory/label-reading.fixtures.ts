// Test fixtures of the label reading (Inventory 32): the bodies of Inventory 30 §5, by hand.
import type { LabelInfo, LabelUse, LotByCode } from './types'

export const LOT_ID = '11111111-1111-4111-8111-111111111111'
export const WHOLE_LOT_ID = '22222222-2222-4222-8222-222222222222'
export const ITEM_ID = '33333333-3333-4333-8333-333333333333'
export const ORDER_ID = '44444444-4444-4444-8444-444444444444'

let next = 0
const uuid = () => `55555555-5555-4555-8555-${String(++next).padStart(12, '0')}`

export function labelUse(overrides: Partial<LabelUse> = {}): LabelUse {
  return {
    id: uuid(),
    lot: { id: LOT_ID, code: 'OP-2026-084', item_name: 'Molho de Tomate Rústico', expires_at: '2026-12-06T11:32:00Z' },
    portion_number: 4,
    portion_label: 'Porção 4 de 10',
    unit: 'kg',
    quantity: '0.500',
    returned_quantity: '0.000',
    remaining_quantity: '0.500',
    actor_name: 'Ana Souza',
    used_at: '2026-12-03T17:10:00Z',
    reference: null,
    returns: [],
    can_return: true,
    needs_password: false,
    return_refusal: null,
    can_label_leftover: true,
    ...overrides,
  }
}

export function labelInfo(overrides: Partial<LabelInfo> = {}): LabelInfo {
  return {
    lot: { id: LOT_ID, code: 'OP-2026-084', item_name: 'Molho de Tomate Rústico', expires_at: '2026-12-06T11:32:00Z' },
    lot_status: 'valid',
    item: { id: ITEM_ID, name: 'Molho de Tomate Rústico', category_name: 'Semi-preparados', unit: 'kg' },
    portioning: 'portions',
    portion_number: 4,
    portion_label: 'Porção 4 de 10',
    label_code: 'OP-2026-084-4',
    status: 'stored',
    quantity: '0.500',
    needs_quantity: false,
    can_use: true,
    use_refusal: null,
    uses: [],
    ...overrides,
  }
}

export function wholeInfo(overrides: Partial<LabelInfo> = {}): LabelInfo {
  return labelInfo({
    lot: { id: WHOLE_LOT_ID, code: 'OP-2026-085', item_name: 'Caldo de Legumes', expires_at: '2026-12-06T11:32:00Z' },
    item: { id: ITEM_ID, name: 'Caldo de Legumes', category_name: 'Semi-preparados', unit: 'kg' },
    portioning: 'whole',
    portion_number: 1,
    portion_label: 'Lote inteiro',
    label_code: 'OP-2026-085-1',
    quantity: null,
    needs_quantity: true,
    ...overrides,
  })
}

export function lotByCode(overrides: Partial<LotByCode> = {}): LotByCode {
  return {
    id: LOT_ID,
    code: 'OP-2026-084',
    item: { id: ITEM_ID, name: 'Molho de Tomate Rústico', unit: 'kg' },
    expires_at: '2026-12-06T11:32:00Z',
    status: 'valid',
    conservation_mode: { name: 'Refrigerado', temperature_range: '0 a 5 °C' },
    portioning: 'portions',
    portions: [1, 2, 3, 4].map((number) => ({
      number,
      kind: 'portion',
      label: `Porção ${number} de 4`,
      quantity: '0.500',
      status: number === 3 ? ('used' as const) : ('stored' as const),
    })),
    ...overrides,
  }
}

export const ok = <T>(data: T) => ({ success: true, data })

export function apiError(code: string, message = 'Recusado.', field: string | null = null) {
  return { success: false, error: { code, message, field, details: field ? [{ field, message }] : [] } }
}
