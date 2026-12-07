// Answers of the stock-count API for tests and stories (fictitious names). Each list fixture has
// only the fields of its *ListOut (docs/_shared/learn, list-fixture-copied-from-detail).
import type {
  CountLabel,
  CountLabelRead,
  ExecutionEvent,
  ExecutionItem,
  Pendings,
  ItemLot,
  ResultItem,
  ResultSummary,
  Round,
  Execution,
  ExecutionListEntry,
  Routine,
  RoutinePreview,
  SelectionPreview,
  Group,
  GroupItem,
  GroupListEntry,
  GroupOption,
  ItemOption,
  Overview,
  Paginated,
  Responsible,
  RoutineListEntry,
} from './types'
import type { CountReport, ReportItem } from './schemas/report.schema'
import type { CmvCycles, Cycle, CycleDetail, IncompleteCycle } from './schemas/cmv.schema'

/** "Today" of the fixtures: Tuesday 24/11/2026 in São Paulo. */
export const TODAY = '2026-11-24'
export const NOW = new Date('2026-11-24T13:00:00Z') // 10:00 in São Paulo

export const MARCOS = { id: '1b2c3d4e-5f60-4a7b-8c9d-0e1f2a3b4c5d', name: 'Marcos Silva' }
export const DAVI = { id: '2c3d4e5f-6071-4b8c-9d0e-1f2a3b4c5d6e', name: 'Davi Santos' }
export const CARLA = { id: '3d4e5f60-7182-4c9d-8e1f-2a3b4c5d6e7f', name: 'Carla Lima' }

export const OVERVIEW: Overview = {
  today: TODAY,
  scheduled_today: 4,
  in_progress: 2,
  awaiting_validation: 3,
  completed_this_month: 18,
  overdue: 1,
  last_complete_count_at: '2026-11-29T22:48:00Z',
}

export const GROUP_OPTIONS: GroupOption[] = [
  { id: '4e5f6071-8293-4d0e-9f2a-3b4c5d6e7f80', name: 'Insumos Secos e Grãos', description: 'Farinhas e grãos', item_count: 18 },
  { id: '5f607182-93a4-4e1f-8a3b-4c5d6e7f8091', name: 'Bebidas do Salão', description: null, item_count: 15 },
]

export const RESPONSIBLES: Responsible[] = [
  { ...MARCOS, role: 'stockist' },
  { ...DAVI, role: 'stockist' },
  { ...CARLA, role: 'admin' },
]

export function routine(overrides: Partial<RoutineListEntry> = {}): RoutineListEntry {
  return {
    id: '6071a2b3-c4d5-4e6f-8a7b-9c0d1e2f3a4b',
    name: 'Estoque Semanal Geral',
    status: 'active',
    modality: 'blind',
    frequency: 'weekly',
    weekdays: [2],
    month_day: null,
    scheduled_time: '08:30:00',
    timezone: 'America/Sao_Paulo',
    default_responsible: MARCOS,
    all_items: false,
    groups: [
      { id: GROUP_OPTIONS[0]!.id, name: 'Insumos Secos', is_active: true },
      { id: '718293a4-b5c6-4d7e-8f90-a1b2c3d4e5f6', name: 'Grãos', is_active: true },
    ],
    unique_item_count: 18,
    next_date: '2026-12-01',
    overdue_date: null,
    startable_date: TODAY,
    can_start: true,
    not_performed_count: 0,
    open_execution: null,
    last_changed_by_name: 'Carla Lima',
    ...overrides,
  }
}

/** The five routines of the frame "1 · Visão Geral — Rotinas". */
export const ROUTINES: RoutineListEntry[] = [
  routine(),
  routine({
    id: '8293a4b5-c6d7-4e8f-9a0b-1c2d3e4f5a6b',
    name: 'Carnes e Proteínas',
    weekdays: [3],
    scheduled_time: '07:00:00',
    default_responsible: DAVI,
    groups: [{ id: '93a4b5c6-d7e8-4f90-8b1c-2d3e4f5a6b7c', name: 'Carnes, Aves, Peixes', is_active: true }],
    unique_item_count: 10,
    next_date: '2026-11-25',
    overdue_date: '2026-11-18',
    startable_date: '2026-11-18',
    not_performed_count: 2,
  }),
  routine({
    id: 'a4b5c6d7-e8f9-4a0b-9c1d-2e3f4a5b6c7d',
    name: 'Bebidas e Bar',
    frequency: 'daily',
    weekdays: null,
    scheduled_time: '07:30:00',
    groups: [{ id: GROUP_OPTIONS[1]!.id, name: 'Bebidas, Destilados', is_active: true }],
    unique_item_count: 15,
    next_date: '2026-11-25',
    startable_date: TODAY,
    can_start: false,
    open_execution: { id: 'b5c6d7e8-f9a0-4b1c-8d2e-3f4a5b6c7d8e', code: 'CT-0031', status: 'in_progress' },
  }),
  routine({
    id: 'c6d7e8f9-a0b1-4c2d-9e3f-4a5b6c7d8e9f',
    name: 'Descartáveis e Embalagens',
    frequency: 'monthly',
    weekdays: null,
    month_day: 31,
    scheduled_time: '09:00:00',
    default_responsible: CARLA,
    groups: [{ id: 'd7e8f9a0-b1c2-4d3e-8f4a-5b6c7d8e9fa0', name: 'Caixas, Sacolas', is_active: true }],
    unique_item_count: 42,
    next_date: '2026-11-30',
    startable_date: null,
    can_start: false,
    open_execution: { id: 'e8f9a0b1-c2d3-4e4f-9a5b-6c7d8e9fa0b1', code: 'CT-0029', status: 'awaiting_validation' },
  }),
  routine({
    id: 'f9a0b1c2-d3e4-4f5a-8b6c-7d8e9fa0b1c2',
    name: 'Hortifrúti Fresco',
    status: 'paused',
    frequency: 'biweekly',
    weekdays: null,
    scheduled_time: '07:00:00',
    default_responsible: DAVI,
    groups: [{ id: '0a1b2c3d-4e5f-4061-9728-394a5b6c7d8e', name: 'Frescos', is_active: true }],
    unique_item_count: 12,
    next_date: null,
    startable_date: null,
    can_start: false,
  }),
]

export function execution(overrides: Partial<ExecutionListEntry> = {}): ExecutionListEntry {
  return {
    id: 'b5c6d7e8-f9a0-4b1c-8d2e-3f4a5b6c7d8e',
    code: 'CT-0031',
    kind: 'regular',
    closing: null,
    closing_missing_items: null,
    scope: 'routine',
    origin: 'routine',
    status: 'in_progress',
    modality: 'blind',
    routine: { id: ROUTINES[2]!.id, name: 'Bebidas e Bar' },
    scheduled_for: TODAY,
    responsible: MARCOS,
    progress: { total: 15, counted: 6, pending: 9, excluded: 0 },
    moved_count: 0,
    day_cancelled: false,
    created_at: '2026-11-24T10:32:00Z',
    started_at: '2026-11-24T10:32:00Z',
    submitted_at: null,
    validated_at: null,
    cancelled_at: null,
    corrects: null,
    corrected_by: null,
    accuracy: null,
    cut_at: null,
    completeness: null,
    missing_items: null,
    reversed_at: null,
    ...overrides,
  }
}

/** The six executions of the frame "2 · Visão Geral — Execuções". */
export const EXECUTIONS: ExecutionListEntry[] = [
  execution(),
  execution({
    id: 'c1d2e3f4-a5b6-4c7d-8e9f-0a1b2c3d4e5f',
    code: 'CT-0030',
    scope: 'categories',
    origin: 'ad_hoc',
    status: 'draft',
    routine: null,
    scheduled_for: null,
    responsible: DAVI,
    progress: { total: 8, counted: 0, pending: 8, excluded: 0 },
    created_at: '2026-11-24T12:10:00Z',
    started_at: null,
  }),
  execution({
    id: 'd2e3f4a5-b6c7-4d8e-9f0a-1b2c3d4e5f60',
    code: 'CT-0029',
    status: 'awaiting_validation',
    modality: 'open',
    routine: { id: ROUTINES[3]!.id, name: 'Descartáveis e Embalagens' },
    scheduled_for: '2026-11-24',
    responsible: CARLA,
    progress: { total: 42, counted: 42, pending: 0, excluded: 0 },
    moved_count: 1,
    submitted_at: '2026-11-24T11:00:00Z',
  }),
  execution({
    id: 'e3f4a5b6-c7d8-4e9f-8a1b-2c3d4e5f6071',
    code: 'CT-0028',
    status: 'completed',
    routine: { id: ROUTINES[0]!.id, name: 'Estoque Semanal Geral' },
    scheduled_for: '2026-11-17',
    progress: { total: 18, counted: 18, pending: 0, excluded: 0 },
    created_at: '2026-11-17T11:30:00Z',
    started_at: '2026-11-17T11:30:00Z',
    submitted_at: '2026-11-17T13:00:00Z',
    validated_at: '2026-11-17T15:00:00Z',
    corrected_by: { id: 'f4a5b6c7-d8e9-4f0a-9b2c-3d4e5f607182', code: 'CT-0032' },
  }),
  execution({
    id: 'a5b6c7d8-e9f0-4a1b-8c3d-4e5f60718293',
    code: 'CT-0027',
    status: 'cancelled',
    routine: { id: ROUTINES[1]!.id, name: 'Carnes e Proteínas' },
    scheduled_for: '2026-11-11',
    responsible: DAVI,
    progress: { total: 0, counted: 0, pending: 0, excluded: 0 },
    day_cancelled: true,
    created_at: '2026-11-11T12:00:00Z',
    started_at: null,
    cancelled_at: '2026-11-11T12:00:00Z',
  }),
  execution({
    id: 'b6c7d8e9-f0a1-4b2c-9d4e-5f60718293a4',
    code: 'CT-0026',
    scope: 'items',
    origin: 'correction',
    status: 'completed',
    modality: 'open',
    routine: null,
    scheduled_for: null,
    progress: { total: 3, counted: 3, pending: 0, excluded: 0 },
    created_at: '2026-11-07T12:00:00Z',
    started_at: '2026-11-07T12:00:00Z',
    submitted_at: '2026-11-07T13:00:00Z',
    validated_at: '2026-11-07T14:00:00Z',
    corrects: { id: '07182930-a4b5-4c6d-8e7f-8091a2b3c4d5', code: 'CT-0025' },
  }),
]

export function page<T>(data: T[], meta: Partial<Paginated<T>['meta']> = {}): Paginated<T> {
  return { data, meta: { page: 1, page_size: 20, total_items: data.length, total_pages: 1, ...meta } }
}

// --- groups (Stock-Count 08) ---------------------------------------------------------------------

export const CATEGORIES = [
  { id: '1a2b3c4d-5e6f-4071-8293-a4b5c6d7e8f9', name: 'Bebidas' },
  { id: '2b3c4d5e-6f70-4182-93a4-b5c6d7e8f9a0', name: 'Secos' },
]

export function groupListEntry(overrides: Partial<GroupListEntry> = {}): GroupListEntry {
  return {
    id: GROUP_OPTIONS[1]!.id,
    name: 'Bebidas do Salão',
    description: 'Garrafas e latas da geladeira do salão',
    is_active: true,
    item_count: 15,
    routines: [{ id: ROUTINES[2]!.id, name: 'Bebidas e Bar' }],
    routine_count: 1,
    last_changed_by_name: 'Marcos Silva',
    created_at: '2026-11-02T13:00:00Z',
    updated_at: '2026-11-12T14:30:00Z',
    ...overrides,
  }
}

/** The six groups of the frame "3 · Grupos de Insumos — Lista". */
export const GROUPS: GroupListEntry[] = [
  groupListEntry({
    id: GROUP_OPTIONS[0]!.id,
    name: 'Insumos Secos e Grãos',
    description: 'Farinhas, grãos, açúcares e especiarias',
    item_count: 18,
    routines: [{ id: ROUTINES[0]!.id, name: 'Estoque Semanal Geral' }],
  }),
  groupListEntry(),
  groupListEntry({
    id: '3c4d5e6f-7081-4293-a4b5-c6d7e8f9a0b1',
    name: 'Carnes e Aves',
    description: null,
    item_count: 10,
    routines: [
      { id: ROUTINES[0]!.id, name: 'Estoque Semanal Geral' },
      { id: ROUTINES[1]!.id, name: 'Carnes e Proteínas' },
      { id: '4d5e6f70-8192-43a4-b5c6-d7e8f9a0b1c2', name: 'Auditoria Mensal' },
    ],
    routine_count: 4,
  }),
  groupListEntry({
    id: '5e6f7081-92a3-44b5-a6d7-e8f9a0b1c2d3',
    name: 'Descartáveis',
    description: 'Caixas, sacolas e copos',
    item_count: 8,
    routines: [],
    routine_count: 0,
  }),
  groupListEntry({
    id: '6f708192-a3b4-45c6-b7e8-f9a0b1c2d3e4',
    name: 'Freezer Antigo',
    description: 'Desativado em outubro',
    is_active: false,
    item_count: 5,
    routines: [],
    routine_count: 0,
  }),
]

export function groupItem(overrides: Partial<GroupItem> = {}): GroupItem {
  return {
    item_id: '708192a3-b4c5-46d7-a8f9-a0b1c2d3e4f5',
    position: 1,
    name: 'Cerveja IPA Artesanal 500 ml',
    sku: 'BEB-0001',
    category: 'Bebidas',
    kind: 'raw',
    unit: 'un',
    is_active: true,
    ...overrides,
  }
}

export const GROUP_ITEMS: GroupItem[] = [
  groupItem(),
  groupItem({ item_id: '8192a3b4-c5d6-47e8-b9a0-b1c2d3e4f5a6', position: 2, name: 'Refrigerante Cola Lata', sku: 'BEB-0002' }),
  groupItem({ item_id: '92a3b4c5-d6e7-48f9-a0b1-c2d3e4f5a6b7', position: 3, name: 'Água Mineral 500 ml', sku: null }),
]

export function group(overrides: Partial<Group> = {}): Group {
  return {
    ...groupListEntry(),
    active_item_count: 3,
    item_count: 3,
    items: GROUP_ITEMS,
    ...overrides,
  }
}

export function itemOption(overrides: Partial<ItemOption> = {}): ItemOption {
  return {
    id: 'a3b4c5d6-e7f8-49a0-b1c2-d3e4f5a6b7c8',
    name: 'Suco de Laranja 1 L',
    sku: 'BEB-0010',
    category: CATEGORIES[0]!,
    unit: 'un',
    kind: 'raw',
    is_resale: true,
    is_active: true,
    ...overrides,
  }
}

export const ITEM_OPTIONS: ItemOption[] = [
  itemOption(),
  itemOption({ id: 'b4c5d6e7-f8a9-40b1-82d3-e4f5a6b7c8d9', name: 'Xarope de Groselha', sku: null, is_resale: false }),
  itemOption({
    id: GROUP_ITEMS[1]!.item_id,
    name: 'Refrigerante Cola Lata',
    sku: 'BEB-0002',
  }),
  itemOption({
    id: 'c5d6e7f8-a9b0-41c2-a3e4-f5a6b7c8d9e0',
    name: 'Calda de Chocolate',
    sku: null,
    category: CATEGORIES[1]!,
    unit: 'l',
    kind: 'semi_prepared',
    is_resale: false,
  }),
]

// --- routines and ad hoc counts (Stock-Count 09) ----------------------------------------------------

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

// --- review and validation (Stock-Count 11) -----------------------------------------------------------

export function resultItem(overrides: Partial<ResultItem> = {}): ResultItem {
  return {
    id: '1c2d3e4f-5a6b-4c7d-8e9f-0a1b2c3d4e5f',
    position: 1,
    item: { id: 'a1b2c3d4-e5f6-4a7b-8c9d-0e1f2a3b4c5d', name: 'Cerveja Long Neck 355 ml', sku: 'BEB-001', category: 'Bebidas', kind: 'raw', unit: 'un' },
    groups: [{ id: GROUP_OPTIONS[1]!.id, name: 'Bebidas do Salão' }],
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
  groups: [{ id: GROUP_OPTIONS[0]!.id, name: 'Insumos Secos e Grãos' }],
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
      kind: 'recounted_after_cut',
      item: { id: RESULT_ITEMS[2]!.id, name: 'Vodka Importada 1 L' },
      order: null,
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

// --- the CMV by closed cycle (Stock-Count 30 and 32) ------------------------------------------------

const cycleEnd = (id: string, code: string, cutAt: string, day: string) => ({ execution: { id, code }, cut_at: cutAt, day })
const noParts = { raw_counted: '0.00', semi_produced: '0.00', semi_out: '0.00', losses: '0.00', surpluses: '0.00', adjustments: '0.00', others: '0.00' }

export const CT0030_END = cycleEnd('d1e2f3a4-b5c6-4d7e-8f90-a1b2c3d4e5f6', 'CT-0030', '2026-11-09T01:41:00Z', '2026-11-08')
export const CT0036_END = cycleEnd('e2f3a4b5-c6d7-4e8f-9a01-b2c3d4e5f607', 'CT-0036', '2026-11-23T01:40:00Z', '2026-11-22')
export const CT0041_END = cycleEnd('b5c6d7e8-f9a0-4b1c-8d2e-3f4a5b6c7d8e', 'CT-0041', '2026-11-30T01:48:00Z', '2026-11-29')
const CT0027_END = cycleEnd('f3a4b5c6-d7e8-4f90-8b12-c3d4e5f60718', 'CT-0027', '2026-11-02T01:35:00Z', '2026-11-01')

/** The cycle of the report G01i-1: opening 927,70 + entries 80,00 − closing 232,00 = 775,70. */
export const CYCLE_CT0041: Cycle = {
  start: CT0036_END,
  end: CT0041_END,
  total: '775.70',
  parts: { raw_counted: '755.50', semi_produced: '76.80', semi_out: '81.80', losses: '3.20', surpluses: '0.00', adjustments: '12.00', others: '0.00' },
  opening_value: '927.70',
  entries_value: '80.00',
  closing_value: '232.00',
  partial_counts: 0,
  revisions: [],
  revenue: null,
  cmv_percent: null,
}

/** G03a: three closed cycles; the second had a partial count and the third was revised by a reversal. */
export const CYCLES: Cycle[] = [
  { ...CYCLE_CT0041, start: CT0027_END, end: CT0030_END, total: '689.40', parts: { ...noParts, raw_counted: '689.40' }, opening_value: '700.00', entries_value: '100.00', closing_value: '110.60' },
  { ...CYCLE_CT0041, start: CT0030_END, end: CT0036_END, total: '1436.05', parts: { ...noParts, raw_counted: '1436.05' }, opening_value: '110.60', entries_value: '1400.00', closing_value: '74.55', partial_counts: 1 },
  {
    ...CYCLE_CT0041,
    total: '761.20',
    revisions: [{ kind: 'reversal', at: '2026-12-06T13:00:00Z', reason: 'Leitura lançada por engano', item: { id: '5a1b2c3d-4e5f-4a6b-8c7d-8e9f0a1b2c30', name: 'Filé mignon' }, movement_type: 'label_use', value: '14.50' }],
  },
]

export const CMV_CYCLES: CmvCycles = { start: '2026-11-01', end: '2026-11-30', total: '2886.65', cycles: CYCLES, incomplete: [] }

export const INCOMPLETE_CYCLE: IncompleteCycle = { start: CT0041_END, end: cycleEnd('a4b5c6d7-e8f9-4a01-8c23-d4e5f6071829', 'CT-0044', '2026-12-07T01:50:00Z', '2026-12-06'), missing_items: 3 }

/** G06n: no closed cycle, one incomplete. */
export const CMV_EMPTY: CmvCycles = { start: '2026-11-30', end: '2026-12-06', total: null, cycles: [], incomplete: [INCOMPLETE_CYCLE] }

const cycleItem = (overrides: Partial<CycleDetail['items'][number]> = {}): CycleDetail['items'][number] => ({
  item_id: '6b2c3d4e-5f6a-4b7c-8d8e-9f0a1b2c3d40',
  name: 'Filé mignon',
  unit: 'kg',
  kind: 'raw',
  opening_value: '400.00',
  entries_value: '80.00',
  closing_value: '120.00',
  cmv: '360.00',
  parts: { ...noParts, raw_counted: '360.00' },
  negative: false,
  ...overrides,
})

/** §10.6: items of the cycle, one of them with a surplus (negative CMV); the totals are the cycle's. */
export const CYCLE_DETAIL: CycleDetail = {
  ...CYCLE_CT0041,
  items: [
    cycleItem({ opening_value: '400.00', entries_value: '80.00', closing_value: '115.00', cmv: '365.00', parts: { ...noParts, raw_counted: '365.00' } }),
    cycleItem({ item_id: '6b2c3d4e-5f6a-4b7c-8d8e-9f0a1b2c3d41', name: 'Molho de Tomate Rústico', kind: 'semi_prepared', opening_value: '300.00', entries_value: '0.00', closing_value: '60.00', cmv: '240.00' }),
    cycleItem({ item_id: '6b2c3d4e-5f6a-4b7c-8d8e-9f0a1b2c3d42', name: 'Tomate italiano', opening_value: '217.70', entries_value: '0.00', closing_value: '42.00', cmv: '175.70' }),
    cycleItem({ item_id: '6b2c3d4e-5f6a-4b7c-8d8e-9f0a1b2c3d43', name: 'Manjericão', opening_value: '10.00', entries_value: '0.00', closing_value: '15.00', cmv: '-5.00', parts: { ...noParts, surpluses: '5.00' }, negative: true }),
  ],
}

// --- the report of the count (Stock-Count 21) ------------------------------------------------------

export function reportItem(overrides: Partial<ReportItem> = {}): ReportItem {
  return {
    item: { id: '5a1b2c3d-4e5f-4a6b-8c7d-8e9f0a1b2c3d', name: 'Filé mignon' },
    stock_item_id: '6b2c3d4e-5f6a-4b7c-8d8e-9f0a1b2c3d4e',
    kind: 'raw',
    unit: 'kg',
    use: 'direct',
    window_start: '2026-11-22T13:40:00Z',
    window_end: '2026-11-29T13:48:00Z',
    real: '9',
    real_value: '540.00',
    estimated: '0',
    estimated_value: '0.00',
    expected: '6',
    expected_value: '360.00',
    sales_gaps: [],
    losses: '0.5',
    losses_value: '30.00',
    unexplained: '2.5',
    unexplained_value: '150.00',
    unexplained_percent: '27.78',
    band: 'red',
    judged: true,
    semi: null,
    cost_missing: false,
    ...overrides,
  }
}

/** G01: a closed week, raw items of each class and band, a semi-prepared one and a return not found. */
export const REPORT: CountReport = {
  execution: { id: 'b5c6d7e8-f9a0-4b1c-8d2e-3f4a5b6c7d8e', code: 'CT-0031' },
  cut_at: '2026-11-29T13:48:00Z',
  completeness: 'complete',
  missing_items: 0,
  cycle: CYCLE_CT0041,
  cycle_status: 'closed',
  items: [
    reportItem(),
    reportItem({
      item: { id: '5a1b2c3d-4e5f-4a6b-8c7d-8e9f0a1b2c31', name: 'Tomate italiano' },
      stock_item_id: '6b2c3d4e-5f6a-4b7c-8d8e-9f0a1b2c3d41',
      use: 'sub_recipe_only',
      real: '14',
      real_value: '112.00',
      estimated: '8',
      estimated_value: '64.00',
      expected: '5.6',
      expected_value: '44.80',
      losses: '0',
      losses_value: '0.00',
      unexplained: '0.4',
      unexplained_value: '3.20',
      unexplained_percent: '2.86',
      band: 'green',
    }),
    reportItem({
      item: { id: '5a1b2c3d-4e5f-4a6b-8c7d-8e9f0a1b2c32', name: 'Alface americana' },
      stock_item_id: '6b2c3d4e-5f6a-4b7c-8d8e-9f0a1b2c3d42',
      unit: 'un',
      window_start: null,
      real: '4',
      real_value: '18.00',
      expected: null,
      expected_value: null,
      sales_gaps: ['missing_days'],
      losses: '1',
      losses_value: '4.50',
      unexplained: null,
      unexplained_value: null,
      unexplained_percent: null,
      band: null,
      judged: false,
    }),
    reportItem({
      item: { id: '5a1b2c3d-4e5f-4a6b-8c7d-8e9f0a1b2c33', name: 'Manjericão' },
      stock_item_id: '6b2c3d4e-5f6a-4b7c-8d8e-9f0a1b2c3d43',
      real: '0.3',
      real_value: '12.00',
      expected: '0.1',
      expected_value: '4.00',
      losses: '0.5',
      losses_value: '20.00',
      unexplained: '-0.3',
      unexplained_value: '-12.00',
      unexplained_percent: '-100',
      band: 'amber',
    }),
    reportItem({
      item: { id: '5a1b2c3d-4e5f-4a6b-8c7d-8e9f0a1b2c34', name: 'Molho de Tomate Rústico' },
      stock_item_id: '6b2c3d4e-5f6a-4b7c-8d8e-9f0a1b2c3d44',
      kind: 'semi_prepared',
      use: 'sub_recipe_only',
      real: '4',
      real_value: '51.20',
      estimated: '1',
      estimated_value: '12.80',
      expected: '2',
      expected_value: '25.60',
      losses: '0',
      losses_value: '0.00',
      unexplained: '0.5',
      unexplained_value: '6.40',
      unexplained_percent: '14.3',
      band: 'amber',
      semi: { read: '3.5', without_reading: '0.5', discarded: '0', surplus: '0' },
    }),
  ],
  returns_not_found: [{ returned_by_name: 'João Ferreira', item: { id: '6b2c3d4e-5f6a-4b7c-8d8e-9f0a1b2c3d44', name: 'Molho de Tomate Rústico' }, labels: 1, quantity: '0.5' }],
}

/** G02: a partial count; it does not close a cycle. */
export const PARTIAL_REPORT: CountReport = {
  ...REPORT,
  completeness: 'partial',
  missing_items: 4,
  cycle: null,
  cycle_status: 'not_a_closing',
}
