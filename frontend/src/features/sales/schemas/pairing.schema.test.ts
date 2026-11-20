import { describe, expect, it } from 'vitest'

import { pairingProducts, PRODUCT_OPTIONS } from '../fixtures'
import { pairingProductSchema, productOptionsSchema, resolveSchema } from './pairing.schema'

const COVERAGE = {
  revenue: { covered: '2935.80', total: '3501.75', percent: '83.8' },
  units: { covered: '42.000', total: '93.500', percent: '44.9' },
}
const COUNTS = { total: 7, linked: 1, ignored: 1, suggested: 4, pending: 1 }

describe('pairing schemas', () => {
  it('accepts a whole resolve, with and without link and suggestion', () => {
    // Sales 12 · case 01
    const parsed = resolveSchema.parse({ products: pairingProducts(), coverage: COVERAGE, counts: COUNTS })

    expect(parsed.products.map((product) => product.status)).toEqual(['suggested', 'suggested', 'linked', 'suggested', 'pending', 'suggested', 'ignored'])
    expect(productOptionsSchema.parse(PRODUCT_OPTIONS).unmarked_items[0]!.is_resale).toBe(false)
  })

  it('refuses a product missing a field', () => {
    // Sales 12 · case 01
    const { no_value: _gone, ...product } = pairingProducts()[0]!

    expect(pairingProductSchema.safeParse(product).success).toBe(false)
    expect(resolveSchema.safeParse({ products: [], coverage: COVERAGE }).success).toBe(false)
  })
})
