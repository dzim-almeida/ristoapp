// Answers of the stock-count API for tests and stories (fictitious names): the review and validation
// (Stock-Count 11), the trail of the result (Stock-Count 12), labels and pendings (Stock-Count 19).
import type {
  CountLabel,
  CountLabelRead,
  Execution,
  ExecutionEvent,
  ItemLot,
  Pendings,
  ResultItem,
  ResultSummary,
  Round,
} from '@/features/stock-count/types'
import { CARLA, DAVI, ITEM_GROUP_OPTIONS, MARCOS } from './overview'
import { executionInProgress, executionItem } from './executions'

export function resultItem(overrides: Partial<ResultItem> = {}): ResultItem {
  return {
    id: '1c2d3e4f-5a6b-4c7d-8e9f-0a1b2c3d4e5f',
    position: 1,
    item: { id: 'a1b2c3d4-e5f6-4a7b-8c9d-0e1f2a3b4c5d', name: 'Cerveja Long Neck 355 ml', sku: 'BEB-001', category: 'Bebidas', kind: 'raw', unit: 'un' },
    groups: [{ id: ITEM_GROUP_OPTIONS[1]!.id, name: 'Bebidas do Salão' }],
    expected: '48.000',
    physical: '41.000',
    difference: '-7.000',
    percent: '-14.58',
    moved_during_count: false,
    round_number: 1,
    recount_count: 0,
    cause: null,
    written_quantity: null,
    estimated_value: '-87.50',
    cost_missing: false,
    written_value: null,
    surplus_status: null,
    ...overrides,
  }
}

/**
 * A count awaiting validation divided into two cards of different responsibles (Stock-Count 58): "Insumos Secos e
 * Grãos" (Marcos, sent by him) and "Bebidas do Salão" (Davi, sent by the admin Carla in his place).
 */
export function executionWithCards(overrides: Partial<Execution> = {}): Execution {
  const base = executionInProgress({ status: 'awaiting_validation', submitted_at: '2026-11-24T12:15:00Z', progress: { total: 15, counted: 14, pending: 0, excluded: 1 } })
  const [dry, drinks, disposable] = base.groups as [Execution['groups'][number], Execution['groups'][number], Execution['groups'][number]]
  return {
    ...base,
    groups: [
      { ...dry, responsible: MARCOS, submitted_at: '2026-11-24T12:05:00Z', submitted_by_name: MARCOS.name },
      { ...drinks, responsible: DAVI, submitted_at: '2026-11-24T12:15:00Z', submitted_by_name: CARLA.name },
      { ...disposable, responsible: MARCOS, submitted_at: '2026-11-24T12:10:00Z', submitted_by_name: MARCOS.name },
    ],
    ...overrides,
  }
}

/** The same count opened before the cards: no card has a responsible (decision 201). */
export const executionWithoutCards = (overrides: Partial<Execution> = {}): Execution =>
  executionWithCards({
    groups: executionWithCards().groups.map((card) => ({ ...card, responsible: null, submitted_at: null, submitted_by_name: null })),
    ...overrides,
  })

/** The rows of the frame "21 · Conferência e validação". */
export const RESULT_ITEMS: ResultItem[] = [
  resultItem(),
  resultItem({
    id: '2d3e4f5a-6b7c-4d8e-9f0a-1b2c3d4e5f60',
    position: 2,
    item: { id: 'b2c3d4e5-f6a7-4b8c-9d0e-1f2a3b4c5d6e', name: 'Refrigerante Cola Lata 350 ml', sku: 'BEB-002', category: 'Bebidas', kind: 'raw', unit: 'un' },
    expected: '45.000',
    physical: '48.000',
    difference: '3.000',
    percent: '6.67',
    estimated_value: '38.00',
  }),
  resultItem({
    id: '3e4f5a6b-7c8d-4e9f-8a1b-2c3d4e5f6071',
    position: 3,
    item: { id: 'c3d4e5f6-a7b8-4c9d-8e0f-1a2b3c4d5e6f', name: 'Vodka Importada 1 L', sku: 'BEB-004', category: 'Destilados', kind: 'raw', unit: 'un' },
    expected: '4.000',
    physical: '0.000',
    difference: '-4.000',
    percent: '-100.00',
    moved_during_count: true,
    estimated_value: '-126.90',
  }),
  resultItem({
    id: '4f5a6b7c-8d9e-4f0a-9b1c-2d3e4f5a6b7c',
    position: 4,
    item: { id: 'd4e5f6a7-b8c9-4d0e-8f1a-2b3c4d5e6f70', name: 'Suco Integral de Laranja 1 L', sku: 'BEB-005', category: 'Bebidas', kind: 'raw', unit: 'un' },
    expected: '6.000',
    physical: '6.000',
    difference: '0.000',
    percent: '0.00',
    estimated_value: '0.00',
  }),
  resultItem({
    id: '5a6b7c8d-9e0f-4a1b-8c2d-3e4f5a6b7c8d',
    position: 5,
    item: { id: 'e5f6a7b8-c9d0-4e1f-8a2b-3c4d5e6f7081', name: 'Molho de Pimenta Artesanal', sku: null, category: 'Preparos', kind: 'semi_prepared', unit: 'kg' },
    expected: '0.000',
    physical: '2.300',
    difference: '2.300',
    percent: null,
    estimated_value: null,
    cost_missing: true,
  }),
]

export const RESULT_SUMMARY: ResultSummary = {
  items_total: 15,
  items_counted: 14,
  items_excluded: 1,
  items_with_difference: 2,
  shortage_count: 3,
  surplus_count: 1,
  accuracy: '85.71',
  moved_items: 2,
  labels_missing: 3,
  items_without_difference: 11,
  shortage_value: '-214.40',
  surplus_value: '38.00',
  net_value: '-176.40',
  items_without_cost: 1,
}

export const ITEM_LOTS: ItemLot[] = [
  { id: '6b7c8d9e-0f1a-4b2c-8d3e-4f5a6b7c8d9e', code: 'L-0231', item: { unit: 'kg' }, expires_at: '2026-12-02T15:00:00Z', balance: '1.500' },
  { id: '7c8d9e0f-1a2b-4c3d-8e4f-5a6b7c8d9e0f', code: 'L-0229', item: { unit: 'kg' }, expires_at: '2026-11-30T15:00:00Z', balance: '0.800' },
]

/** Two rounds of an item, the newest first. */
export const ROUNDS: Round[] = [
  {
    number: 2,
    kind: 'recount',
    status: 'submitted',
    reference_balance: '48.000',
    reference_taken_at: '2026-11-24T13:00:00Z',
    moved_during_count: false,
    requested_by_name: 'Carla Lima',
    request_reason: 'Diferença grande demais para a semana.',
    started_at: '2026-11-24T13:00:00Z',
    submitted_at: '2026-11-24T13:20:00Z',
    measurements: [executionItem().measurements[1]!],
  },
  {
    number: 1,
    kind: 'initial',
    status: 'superseded',
    reference_balance: '48.000',
    reference_taken_at: '2026-11-24T10:32:00Z',
    moved_during_count: false,
    requested_by_name: null,
    request_reason: null,
    started_at: '2026-11-24T10:32:00Z',
    submitted_at: '2026-11-24T12:15:00Z',
    measurements: executionItem().measurements,
  },
]

// --- result (Stock-Count 12) ---------------------------------------------------------------------

const event = (id: string, overrides: Partial<ExecutionEvent>): ExecutionEvent => ({
  id,
  event_type: 'started',
  item: null,
  actor_name: 'Marcos Silva',
  reason: null,
  details: null,
  created_at: '2026-11-24T10:32:00Z',
  ...overrides,
})

/** The five events of the frame, newest first. */
export const EVENTS: ExecutionEvent[] = [
  event('1a1a1a1a-1a1a-4a1a-8a1a-1a1a1a1a1a1a', {
    event_type: 'validated',
    actor_name: 'Carlos André',
    details: { accepted_moved: 2, items: 14 },
    created_at: '2026-11-24T13:02:00Z',
  }),
  event('2b2b2b2b-2b2b-4b2b-8b2b-2b2b2b2b2b2b', {
    event_type: 'recount_requested',
    actor_name: 'Carlos André',
    item: { id: '3e4f5a6b-7c8d-4e9f-8a1b-2c3d4e5f6071', name: 'Vodka Importada 1 L' },
    reason: 'Diferença de 4 garrafas parece erro de contagem.',
    details: { round: 2, responsible: 'Marcos Silva' },
    created_at: '2026-11-24T12:40:00Z',
  }),
  event('3c3c3c3c-3c3c-4c3c-8c3c-3c3c3c3c3c3c', { event_type: 'submitted', details: { items: 15, excluded: 1 }, created_at: '2026-11-24T12:15:00Z' }),
  event('4d4d4d4d-4d4d-4d4d-8d4d-4d4d4d4d4d4d', {
    event_type: 'item_excluded',
    actor_name: 'Carlos André',
    item: { id: '9e0f1a2b-3c4d-4e5f-8a6b-7c8d9e0f1a2b', name: 'Água com Gás 500 ml' },
    reason: 'Garrafa quebrada, item descontinuado.',
    details: { name: 'Água com Gás 500 ml' },
    created_at: '2026-11-24T11:05:00Z',
  }),
  event('5e5e5e5e-5e5e-4e5e-8e5e-5e5e5e5e5e5e', { event_type: 'started', details: { scope: 'routine', modality: 'blind', items: 15 }, created_at: '2026-11-24T10:32:00Z' }),
]

/** A change of responsible, as the trail of the progress and the review shows it (Stock-Count 14 §6.1). */
export const ASSIGNED_EVENT: ExecutionEvent = event('6f6f6f6f-6f6f-4f6f-8f6f-6f6f6f6f6f6f', {
  event_type: 'assigned',
  actor_name: 'Carlos André',
  reason: null,
  details: { from: 'Marcos Silva', to: 'Davi Santos' },
  created_at: '2026-11-24T11:20:00Z',
})

// --- labels and pendings (Stock-Count 19) ----------------------------------------------------------

/** A semi-prepared item of CT-0031, counted by its labels. */
export const SEMI_ITEM = executionItem({
  id: '8d9e0f1a-2b3c-4d4e-8f5a-6b7c8d9e0f1a',
  position: 3,
  item: {
    id: '9e0f1a2b-3c4d-4e5f-8a6b-7c8d9e0f1a2b',
    name: 'Molho de Tomate da Casa',
    sku: null,
    category: 'Preparos',
    kind: 'semi_prepared',
    unit: 'kg',
    base_unit: 'g',
    packages: [],
  },
  status: 'counted',
  version: 2,
  groups: [{ id: ITEM_GROUP_OPTIONS[0]!.id, name: 'Insumos Secos e Grãos' }],
  measurements: [],
  total: null,
  labels_read: 2,
})

/** Portions of the lot L-0231 of the sauce: two read, one used and found. */
export function countLabel(overrides: Partial<CountLabel> = {}): CountLabel {
  return {
    portion_id: 'a0b1c2d3-e4f5-4a6b-8c7d-8e9f0a1b2c3d',
    lot_id: ITEM_LOTS[0]!.id,
    lot_code: 'L-0231',
    label: 'Porção 1',
    label_code: 'L-0231-1',
    portioning: 'portions',
    read_at: '2026-11-24T10:42:00Z',
    read_by_name: 'Marcos Silva',
    weight: null,
    already_used: false,
    ...overrides,
  }
}

export const ITEM_LABELS: CountLabel[] = [
  countLabel(),
  countLabel({ portion_id: 'b1c2d3e4-f5a6-4b7c-8d8e-9f0a1b2c3d4e', label: 'Porção 2', label_code: 'L-0231-2' }),
  countLabel({ portion_id: 'c2d3e4f5-a6b7-4c8d-9e9f-0a1b2c3d4e5f', label: 'Porção 3', label_code: 'L-0231-3', already_used: true }),
]

/** The pot of a whole lot, read and weighed. */
export const POT_LABEL = countLabel({
  portion_id: 'd3e4f5a6-b7c8-4d9e-8f0a-1b2c3d4e5f60',
  lot_id: 'e4f5a6b7-c8d9-4e0f-9a1b-2c3d4e5f6071',
  lot_code: 'L-0240',
  label: 'Lote inteiro',
  label_code: 'L-0240',
  portioning: 'whole',
  weight: '1.250',
})

export const COUNT_LABEL_READ: CountLabelRead = {
  label: countLabel(),
  item: { id: SEMI_ITEM.id, name: 'Molho de Tomate da Casa', status: 'counted', version: 2 },
}

/** The pendings of CT-0031 in review: one of each kind and the five warnings. */
export const PENDINGS: Pendings = {
  cut_at: '2026-11-24T14:10:00Z',
  required: [
    {
      kind: 'recount',
      item: { id: RESULT_ITEMS[0]!.id, name: 'Cerveja Long Neck 355 ml' },
      label: null,
      quantity: null,
      tolerance: null,
      reason: 'other_count',
      exit: null,
      use_id: null,
    },
    {
      kind: 'surplus_above_tolerance',
      item: { id: RESULT_ITEMS[1]!.id, name: 'Refrigerante Cola Lata 350 ml' },
      label: null,
      quantity: '3.000',
      tolerance: '2.250',
      reason: null,
      exit: null,
      use_id: null,
    },
    {
      kind: 'used_label_found',
      item: { id: RESULT_ITEMS[4]!.id, name: 'Molho de Pimenta Artesanal' },
      label: { portion_id: ITEM_LABELS[2]!.portion_id, lot_code: 'L-0231', label: 'Porção 3', label_code: 'L-0231-3' },
      quantity: '0.500',
      tolerance: null,
      reason: null,
      exit: 'reading',
      use_id: '3c4d5e6f-7a8b-4c9d-8e0f-1a2b3c4d5e6f',
    },
  ],
  unread_labels: [],
  missing_at_closing: [],
  closing: null,
  warnings: [
    {
      kind: 'consumption_below_estimate',
      item: { id: RESULT_ITEMS[3]!.id, name: 'Suco Integral de Laranja 1 L' },
      order: null,
      real: '2.000',
      estimated: '6.000',
      received_at: null,
    },
    {
      kind: 'order_open_at_cut',
      item: null,
      order: { id: 'f5a6b7c8-d9e0-4f1a-8b2c-3d4e5f607182', code: 'OP-0112', recipe_name: 'Molho de Tomate da Casa' },
      real: null,
      estimated: null,
      received_at: null,
    },
    {
      kind: 'order_completed_while_measuring',
      item: null,
      order: { id: 'a6b7c8d9-e0f1-4a2b-9c3d-4e5f60718293', code: 'OP-0113', recipe_name: 'Caldo de Legumes' },
      real: null,
      estimated: null,
      received_at: null,
    },
    {
      kind: 'purchase_after_marker',
      item: { id: RESULT_ITEMS[1]!.id, name: 'Refrigerante Cola Lata 350 ml' },
      order: null,
      real: '10.000',
      estimated: null,
      received_at: '2026-11-24T12:00:00Z',
    },
  ],
  completeness: 'complete',
  missing_items: 0,
}
