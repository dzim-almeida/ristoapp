import { describe, expect, it } from 'vitest'

import { lotRef, preview, previewItem } from '../fixtures'
import { orderPreviewSchema, orderVolumeSchema } from './new-order.schema'

describe('new order schemas', () => {
  it('accepts a preview with use_first empty and with three lots, without stock', () => {
    // Production 05 · case 01; Production 21 · case 4
    const lots = [lotRef('OP-2026-077', '2026-11-05T12:00:00Z', '77'), lotRef('OP-2026-078', '2026-11-06T12:00:00Z', '78'), lotRef('OP-2026-079', '2026-11-07T12:00:00Z', '79')]
    const value = preview([previewItem('caldo', { use_first: lots }), previewItem('alho')])

    expect(orderPreviewSchema.parse(value)).toEqual(value)
    expect(orderPreviewSchema.parse({ ...value, can_open: true, items: value.items.map((item) => ({ ...item, free_quantity: '1.000' })) })).toEqual(value)
  })

  it('refuses a volume of zero, with four places or not a number', () => {
    // Production 05 · case 02 ("1,2345" reaches the schema as "1.2345")
    for (const volume of ['0', '0.000', '1.2345', 'abc', '']) expect(orderVolumeSchema.safeParse(volume).success).toBe(false)
    for (const volume of ['3', '0.5', '15.250', '999999.999']) expect(orderVolumeSchema.safeParse(volume).success).toBe(true)
  })
})
