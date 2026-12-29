import { describe, expect, it } from 'vitest'

import { COUNT_LABEL_READ, cookItem, executionItem, POT_LABEL, SEMI_ITEM } from '../test-support/fixtures'
import { cookItemSchema, countLabelReadSchema, countLabelSchema, executionItemSchema, itemSchema } from './item.schema'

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

describe('item schema for the cook (Stock-Count 57)', () => {
  it('reads an item without other_executions nor expected as the cook\'s, and keeps expected in the open one', () => {
    // Stock-Count 57 · case 10
    const item = cookItem()
    expect(item).not.toHaveProperty('other_executions')
    const parsed = executionItemSchema.parse(item)
    expect(parsed).not.toHaveProperty('expected')
    expect(parsed).not.toHaveProperty('other_executions')
    expect(cookItemSchema.safeParse(item).success).toBe(true)
    expect(executionItemSchema.parse({ ...executionItem(), expected: '48.000' })).toMatchObject({ expected: '48.000' })
    expect(executionItemSchema.safeParse({ ...item, status: 'lost' }).success).toBe(false)
  })
})

describe('item schema after Stock-Count 19', () => {
  it('reads labels_read, pots_weighed and measured_at', () => {
    // Stock-Count 19 · case 02
    const item = itemSchema.parse(executionItem({ labels_read: 4, pots_weighed: 1, measured_at: '2026-11-24T10:40:00Z' }))
    expect(item).toMatchObject({ labels_read: 4, pots_weighed: 1, measured_at: '2026-11-24T10:40:00Z' })
    const { labels_read: _labels, ...withoutLabels } = executionItem()
    expect(itemSchema.safeParse(withoutLabels).success).toBe(false)
  })

  it('reads the label read in the count, with the item it went to', () => {
    // Stock-Count 19 · case 01
    const read = countLabelReadSchema.parse(COUNT_LABEL_READ)
    expect(read.item).toEqual({ id: SEMI_ITEM.id, name: 'Molho de Tomate da Casa', status: 'counted', version: 2 })
    expect(read.label.already_used).toBe(false)
    expect(countLabelSchema.parse(POT_LABEL)).toMatchObject({ portioning: 'whole', weight: '1.250' })
    expect(countLabelSchema.safeParse({ ...POT_LABEL, portioning: 'half' }).success).toBe(false)
  })
})
