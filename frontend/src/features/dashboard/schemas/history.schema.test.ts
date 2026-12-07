import { describe, expect, it } from 'vitest'

import { HISTORY_1, HISTORY_8, HISTORY_EMPTY } from '../fixtures'

import { countHistorySchema } from './history.schema'

describe('countHistorySchema', () => {
  it('accepts the answer with 8, 1 and no cycles', () => {
    // Dashboard 14 §12, case 3
    for (const data of [HISTORY_8, HISTORY_1, HISTORY_EMPTY]) expect(countHistorySchema.parse(data)).toEqual(data)
  })
})
