// What the API answers the cook (Stock-Count 50 §5; Stock-Count 57): his cards only, no responsible, no value.
import type { CookCard, CookExecution, CookExecutionListEntry, CookItem } from '@/features/stock-count/types'
import { ITEM_GROUP_OPTIONS } from './overview'
import { executionItem } from './executions'

/** A card of the cook, not sent, 2 of 6 counted. */
export function cookCard(overrides: Partial<CookCard> = {}): CookCard {
  return {
    id: ITEM_GROUP_OPTIONS[1]!.id,
    name: 'Bebidas do Salão',
    position: 2,
    total: 6,
    counted: 2,
    excluded: 0,
    submitted_at: null,
    submitted_by_name: null,
    ...overrides,
  }
}

/** One line of "Minhas contagens": CT-0031 in progress with one card of the cook. */
export function cookExecutionEntry(overrides: Partial<CookExecutionListEntry> = {}): CookExecutionListEntry {
  return {
    id: 'b5c6d7e8-f9a0-4b1c-8d2e-3f4a5b6c7d8e',
    code: 'CT-0031',
    name: 'Câmara fria — sexta',
    display_name: 'Câmara fria — sexta',
    status: 'in_progress',
    started_at: '2026-11-24T10:32:00Z',
    cards: [cookCard()],
    ...overrides,
  }
}

/** The detail the cook reads: the entry and the instructions. */
export function cookExecution(overrides: Partial<CookExecution> = {}): CookExecution {
  return { ...cookExecutionEntry(), instructions: 'Contar primeiro a geladeira do salão.', ...overrides }
}

/** An item as the cook reads it: no expected balance and no other open counts. */
export function cookItem(overrides: Partial<CookItem> = {}): CookItem {
  const { other_executions: _otherExecutions, ...item } = executionItem() as ReturnType<typeof executionItem> & { other_executions: unknown }
  void _otherExecutions
  return { ...(item as CookItem), ...overrides }
}
