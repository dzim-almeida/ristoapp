import { describe, expect, it } from 'vitest'

import { BOX_12 } from '../test-support/fixtures'
import { measurementRowSchema, toMeasurementsBody } from './measurement-form.schema'

describe('measurement form schema', () => {
  it.each([
    ['negative', { quantity: '-1', unit: 'un', packageId: null }],
    ['4 places', { quantity: '1.2345', unit: 'un', packageId: null }],
    ['blank', { quantity: null, unit: 'un', packageId: null }],
    ['unit and package', { quantity: '1', unit: 'un', packageId: BOX_12.id }],
    ['neither', { quantity: '1', unit: null, packageId: null }],
  ])('refuses a row with a %s quantity or choice', (_case, row) => {
    // Stock-Count 10 · case 02
    expect(measurementRowSchema.safeParse(row).success).toBe(false)
  })

  it('builds the PATCH body, and nothing while a row is blank', () => {
    expect(
      toMeasurementsBody(3, [
        { quantity: '3', unit: null, packageId: BOX_12.id },
        { quantity: '0.5', unit: 'un', packageId: null },
      ]),
    ).toEqual({ version: 3, measurements: [{ quantity: '3', package_id: BOX_12.id }, { quantity: '0.5', unit: 'un' }] })
    expect(toMeasurementsBody(3, [{ quantity: null, unit: 'un', packageId: null }])).toBeNull()
    expect(toMeasurementsBody(3, [])).toBeNull()
  })
})
