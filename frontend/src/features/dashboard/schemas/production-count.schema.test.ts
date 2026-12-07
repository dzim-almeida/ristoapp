import { describe, expect, it } from 'vitest'

import { PRODUCTION_COUNT_EMPTY, PRODUCTION_COUNT_READY } from '../fixtures'

import { productionCountSchema } from './production-count.schema'

describe('productionCountSchema', () => {
  it('accepts the ready answer and the empty one', () => {
    // Dashboard 11 §11, case 1
    expect(productionCountSchema.parse(PRODUCTION_COUNT_READY)).toEqual(PRODUCTION_COUNT_READY)
    expect(productionCountSchema.parse(PRODUCTION_COUNT_EMPTY)).toEqual(PRODUCTION_COUNT_EMPTY)
  })
})
