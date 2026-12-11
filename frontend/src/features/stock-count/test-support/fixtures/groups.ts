// Answers of the stock-count API for tests and stories (fictitious names): groups, their items and the
// item options (Stock-Count 08).
import type { Group, GroupItem, GroupListEntry, ItemOption } from '@/features/stock-count/types'
import { GROUP_OPTIONS, ROUTINES } from './overview'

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
