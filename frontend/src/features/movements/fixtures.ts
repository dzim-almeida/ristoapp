// Movements as the API answers them, for tests and stories (Transactions 02 §4.2).
import type { Movement, MovementItem, MovementPackage, MovementsSummary, Paginated } from './types'

export const ITEM_ID = '6f1c2a3b-4d5e-4f60-8a7b-9c0d1e2f3a4b'

export function movement(overrides: Partial<Movement> = {}): Movement {
  return {
    id: '3f2a9c1b-0d4e-4a5f-8b6c-7d8e9f0a1b2c',
    code: 'MV-3F2A9C1B',
    created_at: '2026-10-13T17:32:10Z',
    movement_type: 'purchase',
    item: { id: ITEM_ID, name: 'Filé mignon', sku: 'PROD-0012', category_name: 'Carnes', unit: 'kg' },
    quantity: '15.000',
    quantity_unit: 'kg',
    stock_quantity: '15.000',
    unit_cost: '100.0000',
    total_value: '1500.00',
    balance_after: '60.500',
    actor_name: 'Rafael Souza',
    reason: 'Recebimento fornecedor JB',
    notes: 'Pedido #PO-3419',
    reversal_of: null,
    reversed_by: null,
    origin: null,
    reference: null,
    is_reversible: true,
    ...overrides,
  }
}

export const OUTGOING = movement({
  id: '7a1b2c3d-4e5f-4a6b-8c7d-9e0f1a2b3c4d',
  code: 'MV-7A1B2C3D',
  movement_type: 'production_use',
  quantity: '-10.000',
  stock_quantity: '-10.000',
  unit_cost: '92.4041',
  total_value: '-924.04',
  balance_after: '50.500',
  reason: 'Requisição cozinha principal — turno jantar',
  notes: null,
})

/** The output of production order OP-2026-084 (Transactions 12): not reversible, with its order. */
export const PRODUCTION_OUTPUT = movement({
  id: '5e6f7a8b-9c0d-4e1f-8a2b-3c4d5e6f7a8b',
  code: 'MV-5E6F7A8B',
  movement_type: 'production_output',
  item: { id: '7f8e9d0c-1b2a-4c3d-8e4f-5a6b7c8d9e0f', name: 'Molho de Tomate Rústico', sku: null, category_name: 'Semi-preparados', unit: 'l' },
  quantity: '15.000',
  quantity_unit: 'L',
  stock_quantity: '15.000',
  unit_cost: '26.5047',
  total_value: '397.57',
  balance_after: '15.000',
  reason: 'Produção: Molho de Tomate Rústico',
  origin: 'production',
  reference: { id: '0b7a9c1e-2f3d-4a5b-8c6d-7e8f9a0b1c01', code: 'OP-2026-084' },
  is_reversible: false,
})

/** A consumption of sale posting VD-2026-001 (Transactions 17): reversed only with the posting. */
export const SALE_CONSUMPTION = movement({
  id: '8c9d0e1f-2a3b-4c4d-8e5f-6a7b8c9d0e1f',
  code: 'MV-8C9D0E1F',
  movement_type: 'sale_consumption',
  quantity: '-1.200',
  stock_quantity: '-1.200',
  unit_cost: '92.4041',
  total_value: '-110.88',
  balance_after: '49.300',
  reason: 'Vendas de 17/11/2026',
  notes: null,
  origin: 'sales',
  reference: { id: '1c2d3e4f-5a6b-4c7d-8e9f-0a1b2c3d4e5f', code: 'VD-2026-001' },
  is_reversible: false,
})

export function page(movements: Movement[], meta: Partial<Paginated<Movement>['meta']> = {}): Paginated<Movement> {
  return { data: movements, meta: { page: 1, page_size: 20, total_items: movements.length, total_pages: 1, ...meta } }
}

export const SUMMARY: MovementsSummary = {
  purchases_value: '1500.00',
  production_use_value: '899.00',
  waste_value: '50.00',
  reversals_count: 12,
}

/** The chosen item of the modal: Filé mignon, 45,5 kg at R$ 89,90/kg (Transactions 02 §10). */
/** "Caixa 12 kg" of the filet (12,000 g), active; and an inactive one, never offered (decision 41). */
export const BOX: MovementPackage = {
  id: '5b6c7d8e-9f01-4a23-8b45-6c7d8e9f0a1b',
  name: 'Caixa 12 kg',
  factor: '12000.0000',
  is_active: true,
}
export const OLD_BUNDLE: MovementPackage = {
  id: '8e9f0a1b-2c3d-4e5f-8a6b-7c8d9e0f1a2b',
  name: 'Fardo antigo',
  factor: '5000.0000',
  is_active: false,
}

export function movementItem(overrides: Partial<MovementItem> = {}): MovementItem {
  return {
    id: ITEM_ID,
    name: 'Filé mignon',
    sku: 'PROD-0012',
    unit: 'kg',
    base_unit: 'g',
    stock: '45.500',
    average_cost: '89.9000',
    last_purchase_cost: '89.9000',
    is_active: true,
    kind: 'raw',
    packages: [BOX, OLD_BUNDLE],
    reserved_quantity: '0.000',
    free_quantity: '45.500',
    reservations: [],
    ...overrides,
  }
}
