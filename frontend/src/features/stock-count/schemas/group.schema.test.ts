import { describe, expect, it } from 'vitest'

import { paginatedEnvelope, successEnvelope } from '@/shared/api/envelope'

import { CATEGORIES, GROUPS, ITEM_OPTIONS, group, page } from '../test-support/fixtures'
import { groupListSchema, groupSchema } from './group.schema'
import { categoryOptionSchema, itemOptionSchema } from './item-option.schema'

describe('group schemas', () => {
  it('accept the answers of the API', () => {
    // Stock-Count 08 · case 01
    expect(paginatedEnvelope(groupListSchema).parse({ success: true, ...page(GROUPS) }).data).toHaveLength(5)
    expect(successEnvelope(groupSchema).parse({ success: true, data: group() }).data.items).toHaveLength(3)
    expect(paginatedEnvelope(itemOptionSchema).parse({ success: true, ...page(ITEM_OPTIONS) }).data).toHaveLength(4)
    expect(successEnvelope(categoryOptionSchema.array()).parse({ success: true, data: CATEGORIES }).data).toHaveLength(2)
  })

  it.each([
    ['list', groupListSchema, GROUPS[0], 'routine_count'],
    ['detail', groupSchema, group(), 'items'],
    ['item', itemOptionSchema, ITEM_OPTIONS[0], 'is_resale'],
  ] as const)('reject a %s without a field', (_name, schema, data, field) => {
    // Stock-Count 08 · case 01
    const missing: Record<string, unknown> = { ...data }
    delete missing[field]

    expect(schema.safeParse(missing).success).toBe(false)
  })
})
