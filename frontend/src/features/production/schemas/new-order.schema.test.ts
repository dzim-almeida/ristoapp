import { describe, expect, it } from 'vitest'

import { preview, previewItem } from '../fixtures'
import { orderPreviewSchema, orderVolumeSchema } from './new-order.schema'

describe('new order schemas', () => {
  it('accepts a preview with one order and the consolidated items', () => {
    // Production 05 · case 01
    const value = preview([previewItem('tomate', { status: 'partial', free_quantity: '5.000' }), previewItem('alho')])

    expect(orderPreviewSchema.parse(value)).toEqual(value)
  })

  it('refuses a volume of zero, with four places or not a number', () => {
    // Production 05 · case 02 ("1,2345" reaches the schema as "1.2345")
    for (const volume of ['0', '0.000', '1.2345', 'abc', '']) expect(orderVolumeSchema.safeParse(volume).success).toBe(false)
    for (const volume of ['3', '0.5', '15.250', '999999.999']) expect(orderVolumeSchema.safeParse(volume).success).toBe(true)
  })
})
