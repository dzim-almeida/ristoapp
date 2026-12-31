// Answers of the stock-count API for tests and stories (fictitious names): the count and its
// progress and measurement (Stock-Count 10).
import type {
  Execution,
  ExecutionItem,
  SelectionPreview,
} from '@/features/stock-count/types'
import type { SalesDay } from '@/features/stock-count/schemas/execution-detail.schema'
import { CARLA, ITEM_GROUP_OPTIONS, execution } from './overview'

export function executionDetail(overrides: Partial<Execution> = {}): Execution {
  return {
    ...execution(),
    timezone: 'America/Sao_Paulo',
    instructions: null,
    created_by_name: 'Carla Lima',
    validated_by_name: null,
    cancelled_by_name: null,
    cancel_reason: null,
    reversed_by_name: null,
    reversal_reason: null,
    last_saved_at: null,
    groups: [],
    overlaps: [],
    sales_day: null,
    ...overrides,
  }
}

/** The day of sales of a closing still to confirm: two nights to choose from (Stock-Count 59). */
export const SALES_DAY: SalesDay = { suggested: '2026-11-23', confirmed: null, earliest: '2026-11-22', latest: '2026-11-24', spans_days: false }

export const SELECTION_PREVIEW: SelectionPreview = {
  item_count: 38,
  skipped_inactive: 2,
  groups: [
    { id: ITEM_GROUP_OPTIONS[0]!.id, name: 'Insumos Secos e Grãos', item_count: 18, responsible: CARLA },
    { id: ITEM_GROUP_OPTIONS[1]!.id, name: 'Bebidas do Salão', item_count: 15, responsible: CARLA },
    { id: ITEM_GROUP_OPTIONS[2]!.id, name: 'Carnes e Aves', item_count: 8, responsible: CARLA },
  ],
  too_large: false,
  closing: false,
}

// --- progress and measurement (Stock-Count 10) -----------------------------------------------------

export const BOX_12 = { id: '0a1b2c3d-4e5f-4a6b-8c7d-8e9f0a1b2c3d', name: 'Caixa', factor: '12.0000' }

/** A measured item of CT-0031: 3 boxes of 12 un and 5 un, 41 un. */
export function executionItem(overrides: Partial<ExecutionItem> = {}): ExecutionItem {
  return {
    id: '1c2d3e4f-5a6b-4c7d-8e9f-0a1b2c3d4e5f',
    position: 1,
    item: {
      id: 'a1b2c3d4-e5f6-4a7b-8c9d-0e1f2a3b4c5d',
      name: 'Cerveja Long Neck 355 ml',
      sku: 'BEB-001',
      category: 'Bebidas',
      kind: 'raw',
      unit: 'un',
      base_unit: 'un',
      packages: [BOX_12],
    },
    status: 'counted',
    version: 3,
    groups: [{ id: ITEM_GROUP_OPTIONS[1]!.id, name: 'Bebidas do Salão' }],
    measurements: [
      {
        id: '2d3e4f5a-6b7c-4d8e-9f0a-1b2c3d4e5f60',
        position: 1,
        quantity: '3.000',
        unit: null,
        package: { id: BOX_12.id, name: BOX_12.name },
        applied_factor: '12.0000',
        created_by_name: 'Marcos Silva',
        created_at: '2026-11-24T10:40:00Z',
      },
      {
        id: '3e4f5a6b-7c8d-4e9f-8a1b-2c3d4e5f6071',
        position: 2,
        quantity: '5.000',
        unit: 'un',
        package: null,
        applied_factor: '1.0000',
        created_by_name: 'Marcos Silva',
        created_at: '2026-11-24T10:40:00Z',
      },
    ],
    total: '41.000',
    excluded: null,
    measured_at: '2026-11-24T10:40:00Z',
    labels_read: 0,
    pots_weighed: 0,
    moved_during_count: false,
    other_executions: [],
    ...overrides,
  }
}

export const PENDING_ITEM = executionItem({
  id: '4f5a6b7c-8d9e-4f0a-9b1c-2d3e4f5a6b7c',
  position: 2,
  item: {
    id: 'b2c3d4e5-f6a7-4b8c-9d0e-1f2a3b4c5d6e',
    name: 'Farinha de Trigo',
    sku: 'SEC-010',
    category: 'Secos',
    kind: 'raw',
    unit: 'kg',
    base_unit: 'g',
    packages: [{ id: '5a6b7c8d-9e0f-4a1b-8c2d-3e4f5a6b7c8d', name: 'Saco', factor: '5000.0000' }],
  },
  status: 'pending',
  version: 1,
  measurements: [],
  total: null,
  measured_at: null,
})

/** CT-0031 in progress, blind, 6 of 15 with 1 excluded, three groups and an overlap. */
export function executionInProgress(overrides: Partial<Execution> = {}): Execution {
  // The cards follow the responsible of the count unless the test says otherwise (Stock-Count 56)
  const owner = overrides.responsible ?? execution().responsible
  const unsent = { responsible: owner, submitted_at: null, submitted_by_name: null }
  return executionDetail({
    progress: { total: 15, counted: 6, pending: 8, excluded: 1 },
    instructions: 'Contar primeiro a geladeira do salão.',
    last_saved_at: '2026-11-24T10:48:00Z',
    groups: [
      { id: ITEM_GROUP_OPTIONS[0]!.id, name: 'Insumos Secos e Grãos', position: 1, total: 6, counted: 4, excluded: 1, ...unsent },
      { id: ITEM_GROUP_OPTIONS[1]!.id, name: 'Bebidas do Salão', position: 2, total: 6, counted: 2, excluded: 0, ...unsent },
      { id: '3c4d5e6f-7081-4293-a4b5-c6d7e8f9a0b1', name: 'Descartáveis', position: 3, total: 4, counted: 0, excluded: 0, ...unsent },
    ],
    overlaps: [{ execution: { id: '6b7c8d9e-0f1a-4b2c-8d3e-4f5a6b7c8d9e', code: 'CT-0030' }, item_count: 2 }],
    ...overrides,
  })
}
