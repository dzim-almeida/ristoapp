// Movements as the API answers them, for tests and stories (Transactions 02 §4.2).
import type { DeclaredLoss, EntrySupplier, LossesSummary, Movement, MovementItem, MovementPackage, MovementsSummary, MyMovement, Paginated, ReversalPreview } from './types'

export const ITEM_ID = '6f1c2a3b-4d5e-4f60-8a7b-9c0d1e2f3a4b'

export function movement(overrides: Partial<Movement> = {}): Movement {
  return {
    id: '3f2a9c1b-0d4e-4a5f-8b6c-7d8e9f0a1b2c',
    code: 'MV-3F2A9C1B',
    created_at: '2026-10-13T17:32:10Z',
    effective_at: '2026-10-13T17:32:10Z',
    movement_type: 'purchase',
    item: { id: ITEM_ID, name: 'Filé mignon', sku: 'PROD-0012', category_name: 'Carnes', unit: 'kg', kind: 'raw' },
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
    compensates: null,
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

/** A new average cost typed by hand (Inventory 60): no quantity, the value is the stock value difference. */
export const COST_ADJUSTMENT = movement({
  id: '8c9d0e1f-2a3b-4c4d-8e5f-6a7b8c9d0e1f',
  code: 'MV-8C9D0E1F',
  movement_type: 'cost_adjustment',
  quantity: '0.000',
  stock_quantity: '0.000',
  unit_cost: '40.0000',
  total_value: '-100.00',
  balance_after: '10.000',
  reason: 'Erro na nota de compra',
  notes: null,
  is_reversible: false,
})

/** The stock that left an item whose unit changed (Inventory 62). */
export const UNIT_CHANGE = movement({
  id: '7b8c9d0e-1f2a-4b3c-8d4e-5f6a7b8c9d0e',
  code: 'MV-7B8C9D0E',
  movement_type: 'unit_change',
  quantity: '-10.000',
  stock_quantity: '-10.000',
  unit_cost: '50.0000',
  total_value: '-500.00',
  balance_after: '0.000',
  reason: 'Troca de unidade: passou para Queijo em un',
  notes: null,
  is_reversible: false,
})

/** The line that closes the value of a reversal made after a cost adjustment (Transactions 25). */
export const COMPENSATION = movement({
  ...COST_ADJUSTMENT,
  id: '9d0e1f2a-3b4c-4d5e-8f6a-7b8c9d0e1f2a',
  code: 'MV-9D0E1F2A',
  unit_cost: '45.0000',
  total_value: '250.00',
  reason: 'Compensação do estorno MV-2A3B4C5D',
  compensates: { id: '2a3b4c5d-6e7f-4a8b-9c0d-1e2f3a4b5c6d', code: 'MV-2A3B4C5D' },
})

export function reversalPreview(overrides: Partial<ReversalPreview> = {}): ReversalPreview {
  return {
    cost_adjusted: true,
    unit: 'kg',
    stock_after: '10.000',
    average_cost_after: '45.0000',
    stock_value_after: '450.00',
    ...overrides,
  }
}

/** The output of production order OP-2026-084 (Transactions 12): not reversible, with its order. */
export const PRODUCTION_OUTPUT = movement({
  id: '5e6f7a8b-9c0d-4e1f-8a2b-3c4d5e6f7a8b',
  code: 'MV-5E6F7A8B',
  movement_type: 'production_output',
  item: { id: '7f8e9d0c-1b2a-4c3d-8e4f-5a6b7c8d9e0f', name: 'Molho de Tomate Rústico', sku: null, category_name: 'Semi-preparados', unit: 'l', kind: 'semi_prepared' },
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

/** What a validated count CT-0041 took out of the raw item (count decision 83): not reversible by hand. */
export const COUNT_CONSUMPTION = movement({
  id: '9d0e1f2a-3b4c-4d5e-8f6a-7b8c9d0e1f2a',
  code: 'MV-9D0E1F2A',
  movement_type: 'count_consumption',
  quantity: '-3.000',
  stock_quantity: '-3.000',
  unit_cost: '92.4041',
  total_value: '-277.21',
  balance_after: '46.300',
  reason: null,
  notes: null,
  origin: 'stock_count',
  reference: { id: '2d3e4f5a-6b7c-4d8e-9f0a-1b2c3d4e5f6a', code: 'CT-0041' },
  is_reversible: false,
})

/** An Entrada written by the first delivery of purchase CP-0042 (Inventory 54, Purchasing 04): reversed only through the purchase. */
export const PURCHASE_ENTRY = movement({
  id: '8c9d0e1f-2a3b-4c4d-8e5f-6a7b8c9d0e1f',
  code: 'MV-8C9D0E1F',
  movement_type: 'purchase',
  quantity: '5.000',
  stock_quantity: '5.000',
  unit_cost: '32.9000',
  total_value: '164.50',
  balance_after: '11.000',
  reason: null,
  notes: null,
  origin: 'purchasing',
  reference: { id: '3e4f5a6b-7c8d-4e9f-8a0b-2c3d4e5f6a7b', code: 'CP-0042' },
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
    ...overrides,
  }
}

// --- declared losses (Transactions 20) ---------------------------------------------------------

export const LOSS_ID = '1b2c3d4e-5f60-4a7b-8c9d-0e1f2a3b4c5d'
export const ACTOR_ID = '99999999-9999-4999-8999-999999999999'

/** A row of the losses tab: open, declared in the app by the stockist. */
export function declaredLoss(overrides: Partial<DeclaredLoss> = {}): DeclaredLoss {
  return {
    id: LOSS_ID,
    item: { id: ITEM_ID, name: 'Filé mignon', unit: 'kg', category_name: 'Carnes' },
    quantity: '2.000',
    unit: 'kg',
    cause: 'spoiled',
    occurred_at: '2026-12-02T14:20:00-03:00',
    notes: null,
    actor_id: ACTOR_ID,
    actor_name: 'Rafael Souza',
    from_device: false,
    reference: null,
    created_at: '2026-12-02T14:25:00-03:00',
    can_edit: true,
    situation: 'open',
    count: null,
    cancelled_at: null,
    cancelled_by_name: null,
    ...overrides,
  }
}

export const LOSSES_SUMMARY: LossesSummary = {
  since: '2026-11-29T23:00:00-03:00',
  open_count: 4,
  open_items: 3,
  top_cause: 'spoiled',
  month: '2026-12',
  exceeding_count: 1,
  last_count: { id: '0c8a3b1e-6f2d-4e7a-9b3c-5d1e2f3a4b5c', code: 'CT-0041' },
  actors: [{ id: ACTOR_ID, name: 'Rafael Souza' }],
}

/** A line of "Minhas movimentações" as the API answers (Inventory 33 §5): a reading by default. */

export function myMovement(overrides: Partial<MyMovement> = {}): MyMovement {
  return {
    id: '7a1b2c3d-4e5f-4a6b-8c7d-000000000001',
    kind: 'label_use',
    occurred_at: '2026-12-03T17:10:00Z',
    actor_name: 'Ana Souza',
    item: { id: ITEM_ID, name: 'Molho de Tomate Rústico', unit: 'kg' },
    quantity: '0.500',
    lot_code: 'OP-2026-084',
    label: 'Porção 3 de 10',
    reference_code: null,
    use_id: '7a1b2c3d-4e5f-4a6b-8c7d-0000000000a1',
    loss_id: null,
    cause: null,
    can_edit: null,
    ...overrides,
  }
}

export const SUPPLIER_ID = '6f1c0b52-1c2d-4e3f-8a4b-5c6d7e8f9a0b'

/** A supplier of the item as the Entrada reads it (Transactions 23). */
export function entrySupplier(overrides: Partial<EntrySupplier> = {}): EntrySupplier {
  return {
    price: '5.2000',
    unit: 'kg',
    supplier: { id: SUPPLIER_ID, name: 'Hortifrúti São José', is_active: true },
    ...overrides,
  }
}
