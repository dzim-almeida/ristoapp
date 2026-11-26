import { describe, expect, it } from 'vitest'

import { executionItem } from '../fixtures'
import { executionItemSchema, itemSchema } from './item.schema'

describe('item schema', () => {
  it('reads ItemOut and ItemOpenOut, with expected only in the open one', () => {
    // Stock-Count 10 · case 01
    const blind = executionItemSchema.parse(executionItem())
    const open = executionItemSchema.parse({ ...executionItem(), expected: '48.000' })

    expect('expected' in blind).toBe(false)
    expect(open).toMatchObject({ expected: '48.000', total: '41.000' })
    expect(itemSchema.safeParse({ ...executionItem(), status: 'lost' }).success).toBe(false)
  })
})
