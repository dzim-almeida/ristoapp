import { describe, expect, it } from 'vitest'

import { COUNT_LABEL_READ, executionItem, POT_LABEL, SEMI_ITEM } from '../test-support/fixtures'
import { countLabelReadSchema, countLabelSchema, executionItemSchema, itemSchema } from './item.schema'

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
