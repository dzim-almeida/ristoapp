// Answers of the stock-count API for tests and stories (fictitious names): routine detail, previews and the
// ad hoc count (Stock-Count 09 and 26), progress and measurement (Stock-Count 10).
import type {
  Execution,
  ExecutionItem,
  Routine,
  RoutinePreview,
  SelectionPreview,
} from '@/features/stock-count/types'
import { GROUP_OPTIONS, ROUTINES, execution, routine } from './overview'

export function routineDetail(overrides: Partial<Routine> = {}): Routine {
  return {
    ...routine({
      groups: [
        { id: GROUP_OPTIONS[0]!.id, name: 'Insumos Secos e Grãos', is_active: true },
        { id: GROUP_OPTIONS[1]!.id, name: 'Bebidas do Salão', is_active: true },
      ],
      unique_item_count: 30,
    }),
    instructions: 'Contar primeiro a geladeira do salão e depois o mezanino.',
    starts_on: '2026-11-03',
    modality_locked: false,
    created_at: '2026-11-02T13:00:00Z',
    updated_at: '2026-11-12T14:30:00Z',
    ...overrides,
  }
}

export const ROUTINE_PREVIEW: RoutinePreview = {
  next_dates: ['2026-11-24', '2026-12-01', '2026-12-08'],
  group_count: 3,
  unique_item_count: 38,
  shared_item_count: 3,
  too_large: false,
}

// --- the routine of all items (Stock-Count 26) -------------------------------------------------------

/** "Contagem completa": every item, 148 today (L02). */
export const ALL_ITEMS_ROUTINE: Routine = routineDetail({
  id: '6071a2b3-c4d5-4e6f-8a7b-9c0d1e2f3a99',
  name: 'Contagem completa',
  all_items: true,
  groups: [],
  unique_item_count: 148,
})

/** The preview of every item: the total of today, no group. */
export const ALL_ITEMS_PREVIEW: RoutinePreview = { ...ROUTINE_PREVIEW, group_count: 0, unique_item_count: 148, shared_item_count: 0 }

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
    ...overrides,
  }
}

export const SELECTION_PREVIEW: SelectionPreview = {
  item_count: 38,
  skipped_inactive: 2,
  groups: [
    { id: GROUP_OPTIONS[0]!.id, name: 'Insumos Secos e Grãos', item_count: 18 },
    { id: GROUP_OPTIONS[1]!.id, name: 'Bebidas do Salão', item_count: 15 },
    { id: '3c4d5e6f-7081-4293-a4b5-c6d7e8f9a0b1', name: 'Carnes e Aves', item_count: 8 },
  ],
  too_large: false,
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
    groups: [{ id: GROUP_OPTIONS[1]!.id, name: 'Bebidas do Salão' }],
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
  return executionDetail({
    routine: { id: ROUTINES[2]!.id, name: 'Bebidas e Bar' },
    progress: { total: 15, counted: 6, pending: 8, excluded: 1 },
    instructions: 'Contar primeiro a geladeira do salão.',
    last_saved_at: '2026-11-24T10:48:00Z',
    groups: [
      { id: GROUP_OPTIONS[0]!.id, name: 'Insumos Secos e Grãos', position: 1, total: 6, counted: 4, excluded: 1 },
      { id: GROUP_OPTIONS[1]!.id, name: 'Bebidas do Salão', position: 2, total: 6, counted: 2, excluded: 0 },
      { id: '3c4d5e6f-7081-4293-a4b5-c6d7e8f9a0b1', name: 'Descartáveis', position: 3, total: 4, counted: 0, excluded: 0 },
    ],
    overlaps: [{ execution: { id: '6b7c8d9e-0f1a-4b2c-8d3e-4f5a6b7c8d9e', code: 'CT-0030' }, item_count: 2 }],
    ...overrides,
  })
}
