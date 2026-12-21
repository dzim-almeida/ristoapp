// Answers of the stock-count API for tests and stories (fictitious names): the people, the Visão Geral,
// the executions of its list and a page (Stock-Count 07 and 54).
import type {
  ExecutionListEntry,
  ItemGroupOption,
  Overview,
  Paginated,
  Responsible,
} from '@/features/stock-count/types'

/** "Today" of the fixtures is Tuesday 24/11/2026 in São Paulo. */
export const NOW = new Date('2026-11-24T13:00:00Z') // 10:00 in São Paulo

export const MARCOS = { id: '1b2c3d4e-5f60-4a7b-8c9d-0e1f2a3b4c5d', name: 'Marcos Silva' }
export const DAVI = { id: '2c3d4e5f-6071-4b8c-9d0e-1f2a3b4c5d6e', name: 'Davi Santos' }
export const CARLA = { id: '3d4e5f60-7182-4c9d-8e1f-2a3b4c5d6e7f', name: 'Carla Lima' }

export const OVERVIEW: Overview = {
  today: '2026-11-24',
  in_progress: 2,
  awaiting_validation: 3,
  completed_this_month: 18,
  last_complete_count_at: '2026-11-29T22:48:00Z',
}

/** The item groups of the company (GET /inventory/groups/options): the cards of the counts (Stock-Count 55). */
export const ITEM_GROUP_OPTIONS: ItemGroupOption[] = [
  { id: '4e5f6071-8293-4d0e-9f2a-3b4c5d6e7f80', name: 'Insumos Secos e Grãos', is_system: false },
  { id: '5f607182-93a4-4e1f-8a3b-4c5d6e7f8091', name: 'Bebidas do Salão', is_system: false },
  { id: '3c4d5e6f-7081-4293-a4b5-c6d7e8f9a0b1', name: 'Carnes e Aves', is_system: false },
]

export const RESPONSIBLES: Responsible[] = [
  { ...MARCOS, role: 'stockist' },
  { ...DAVI, role: 'stockist' },
  { ...CARLA, role: 'admin' },
  { id: '9a8b7c6d-5e4f-4a3b-8c2d-1e0f9a8b7c6d', name: 'Iara Costa', role: 'cook' },
]

export function execution(overrides: Partial<ExecutionListEntry> = {}): ExecutionListEntry {
  return {
    id: 'b5c6d7e8-f9a0-4b1c-8d2e-3f4a5b6c7d8e',
    code: 'CT-0031',
    name: 'Câmara fria — sexta',
    display_name: 'Câmara fria — sexta',
    kind: 'regular',
    closing: null,
    closing_missing_items: null,
    scope: 'items',
    origin: 'ad_hoc',
    status: 'in_progress',
    modality: 'blind',
    routine: null,
    scheduled_for: null,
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

/** A count opened before Stock-Count 49 by a routine: no name, the code is its title (decision 201). */
export function oldRoutineExecution(overrides: Partial<ExecutionListEntry> = {}): ExecutionListEntry {
  return execution({
    id: 'c7d8e9f0-a1b2-4c3d-8e4f-5a6b7c8d9e0f',
    code: 'CT-0040',
    name: null,
    display_name: 'CT-0040',
    scope: 'routine',
    origin: 'routine',
    routine: { id: '6071a2b3-c4d5-4e6f-8a7b-9c0d1e2f3a4b', name: 'Semanal' },
    scheduled_for: '2026-11-24',
    ...overrides,
  })
}

/** The six executions of the frame "2 · Visão Geral — Execuções". */
export const EXECUTIONS: ExecutionListEntry[] = [
  execution(),
  execution({
    id: 'c1d2e3f4-a5b6-4c7d-8e9f-0a1b2c3d4e5f',
    code: 'CT-0030',
    name: 'Bebidas do bar',
    display_name: 'Bebidas do bar',
    scope: 'items',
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
    name: 'Descartáveis e embalagens',
    display_name: 'Descartáveis e embalagens',
    responsible: CARLA,
    progress: { total: 42, counted: 42, pending: 0, excluded: 0 },
    moved_count: 1,
    submitted_at: '2026-11-24T11:00:00Z',
  }),
  execution({
    id: 'e3f4a5b6-c7d8-4e9f-8a1b-2c3d4e5f6071',
    code: 'CT-0028',
    status: 'completed',
    name: null,
    display_name: 'CT-0028',
    scope: 'routine',
    origin: 'routine',
    routine: { id: '6071a2b3-c4d5-4e6f-8a7b-9c0d1e2f3a4b', name: 'Estoque Semanal Geral' },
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
    name: 'Carnes e proteínas',
    display_name: 'Carnes e proteínas',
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
    name: 'Corretiva de Vodka',
    display_name: 'Corretiva de Vodka',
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
