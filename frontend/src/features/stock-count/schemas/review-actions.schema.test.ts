import { describe, expect, it } from 'vitest'

import { reverseCountSchema, reviewReasonSchema, VALIDATION_CAUSES, type ValidateBody } from './review-actions.schema'

describe('review reason', () => {
  it('takes 10 to 500 characters', () => {
    // Stock-Count 11 · case 05
    expect(reviewReasonSchema.safeParse('a'.repeat(9)).success).toBe(false)
    expect(reviewReasonSchema.safeParse('a'.repeat(501)).success).toBe(false)
    expect(reviewReasonSchema.safeParse('a'.repeat(10)).success).toBe(true)
    expect(reviewReasonSchema.safeParse('a'.repeat(500)).success).toBe(true)
  })
})

describe('validate body', () => {
  it('has no accepted moved items: the pendings replaced them', () => {
    // Stock-Count 19 · case 04
    const body: ValidateBody = {
      purchases_attested: true,
      causes: [{ item_id: 'a', cause: 'breakage' }],
      accepted_surpluses: [{ item_id: 'b', reason: 'Sobra conferida na câmara fria.' }],
      kept_surpluses: [],
      found_labels: [{ portion_id: 'c', action: 'justify', reason: 'A porção continua usada na cozinha.' }],
      discards: [],
      unread_labels: [],
      read_reversals: [],
    }
    expect('accepted_moved_item_ids' in body).toBe(false)
    expect(VALIDATION_CAUSES).toEqual(['breakage', 'waste', 'unlogged_consumption', 'unidentified'])
  })
})

describe('reverse count body', () => {
  it('takes a trimmed reason of 10 to 500 characters and a password', () => {
    // Stock-Count 20 · case 2
    expect(reverseCountSchema.parse({ reason: '  Contagem feita no depósito errado.  ', password: 'senha-ficticia' })).toEqual({
      reason: 'Contagem feita no depósito errado.',
      password: 'senha-ficticia',
    })
    expect(reverseCountSchema.safeParse({ reason: `  ${'a'.repeat(9)}  `, password: 'x' }).success).toBe(false)
    expect(reverseCountSchema.safeParse({ reason: 'a'.repeat(501), password: 'x' }).success).toBe(false)
    expect(reverseCountSchema.safeParse({ reason: 'a'.repeat(10), password: '' }).success).toBe(false)
  })
})
