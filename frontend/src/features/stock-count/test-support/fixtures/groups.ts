// Answers of the stock-count API for tests and stories (fictitious names): the categories and the item
// options of the selection of a count (Stock-Count 08).
import type { ItemOption } from '@/features/stock-count/types'

export const CATEGORIES = [
  { id: '1a2b3c4d-5e6f-4071-8293-a4b5c6d7e8f9', name: 'Bebidas' },
  { id: '2b3c4d5e-6f70-4182-93a4-b5c6d7e8f9a0', name: 'Secos' },
]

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
    id: '8192a3b4-c5d6-47e8-b9a0-b1c2d3e4f5a6',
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
